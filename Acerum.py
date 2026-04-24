#!/usr/bin/env python3
import os
import sys
import time
import argparse
import threading
import queue as queue_module

import requests

TEMP_DIR = ".acerum_parts"

def human_readable_size(size: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} PB"

class AcerumSmartDownloader:
    def __init__(self, url: str, output: str = None, max_threads: int = 32):
        self.url = url
        self.output = output or self._extract_filename(url)
        self.max_threads = max_threads
        self.block_size = 1024 * 1024
        self.min_speed_per_thread = 1024 * 1024
        self.lock = threading.Lock()
        self.downloaded_bytes = 0
        self.stop_event = threading.Event()

    @staticmethod
    def _extract_filename(url: str) -> str:
        fname = url.rstrip("/").split("/")[-1]
        return fname if fname else "downloaded_file"

    def _get_file_info(self):
        with requests.head(self.url, allow_redirects=True, timeout=15) as resp:
            resp.raise_for_status()
            accept_ranges = resp.headers.get("Accept-Ranges", "").lower()
            content_length = resp.headers.get("Content-Length")
            if content_length:
                size = int(content_length)
            else:
                size = None
                accept_ranges = "none"
            return size, accept_ranges == "bytes"

    def _download_single(self):
        print("Server does not support partial downloads. Downloading in single thread.")
        with requests.get(self.url, stream=True, timeout=30) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("Content-Length", 0))
            downloaded = 0
            start_time = time.time()
            with open(self.output, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total:
                            percent = (downloaded / total) * 100
                            elapsed = time.time() - start_time
                            speed = downloaded / elapsed if elapsed > 0 else 0
                            sys.stdout.write(
                                f"\rDownloading: {human_readable_size(downloaded)} / "
                                f"{human_readable_size(total)} ({percent:.1f}%) "
                                f"{human_readable_size(speed)}/s   "
                            )
                            sys.stdout.flush()
        print(f"\nFile saved: {self.output}")

    def _download_block(self, start: int, end: int, block_index: int):
        headers = {"Range": f"bytes={start}-{end}"}
        part_path = os.path.join(TEMP_DIR, f"part_{block_index:06d}")
        try:
            with requests.get(self.url, headers=headers, stream=True, timeout=30) as resp:
                resp.raise_for_status()
                with open(part_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            with self.lock:
                                self.downloaded_bytes += len(chunk)
        except Exception as e:
            print(f"\nBlock {block_index} error: {e}")
            self.stop_event.set()
            raise

    def _worker(self, block_queue: queue_module.Queue):
        while not self.stop_event.is_set():
            try:
                start, end, block_index = block_queue.get(timeout=1)
            except queue_module.Empty:
                continue
            self._download_block(start, end, block_index)
            block_queue.task_done()

    def _merge_blocks(self, total_blocks: int, output_path: str):
        with open(output_path, "wb") as outfile:
            for i in range(total_blocks):
                part_path = os.path.join(TEMP_DIR, f"part_{i:06d}")
                with open(part_path, "rb") as infile:
                    outfile.write(infile.read())
                os.remove(part_path)
        os.rmdir(TEMP_DIR)

    def download(self):
        size, supports_ranges = self._get_file_info()
        if not supports_ranges or size is None or size == 0:
            return self._download_single()

        size_mb = size / (1024 * 1024)
        initial_threads = max(1, min(int(size_mb // 10), self.max_threads))
        print(f"File size: {human_readable_size(size)} (~{size_mb:.1f} MB)")
        print(f"Starting threads: {initial_threads} (1 thread per 10 MB, max {self.max_threads})")

        os.makedirs(TEMP_DIR, exist_ok=True)

        total_blocks = (size + self.block_size - 1) // self.block_size
        block_queue = queue_module.Queue()
        for i in range(total_blocks):
            start = i * self.block_size
            end = min(start + self.block_size - 1, size - 1)
            block_queue.put((start, end, i))

        threads = []
        for _ in range(initial_threads):
            t = threading.Thread(target=self._worker, args=(block_queue,))
            t.start()
            threads.append(t)

        start_time = time.time()
        while not self.stop_event.is_set():
            time.sleep(2)
            with self.lock:
                current_downloaded = self.downloaded_bytes
            elapsed = time.time() - start_time
            if elapsed > 0:
                total_speed = current_downloaded / elapsed
                current_threads = len(threads)
                speed_per_thread = total_speed / current_threads if current_threads else 0

                sys.stdout.write(
                    f"\rProgress: {human_readable_size(current_downloaded)} / "
                    f"{human_readable_size(size)} "
                    f"({current_downloaded / size * 100:.1f}%) | "
                    f"Speed: {human_readable_size(total_speed)}/s | "
                    f"Threads: {current_threads} | "
                    f"Per thread: {human_readable_size(speed_per_thread)}/s   "
                )
                sys.stdout.flush()

                if (speed_per_thread < self.min_speed_per_thread
                        and current_threads < self.max_threads):
                    t = threading.Thread(target=self._worker, args=(block_queue,))
                    t.start()
                    threads.append(t)
                    print(f"\n  >> Added thread. Total threads: {len(threads)}")

            with self.lock:
                if current_downloaded >= size:
                    self.stop_event.set()
                    break

        for t in threads:
            t.join()

        print("\nMerging blocks...")
        self._merge_blocks(total_blocks, self.output)
        print(f"Done: {self.output}")

def main():
    parser = argparse.ArgumentParser(description="Acerum Smart - intelligent multi-threaded downloader.")
    parser.add_argument("url", help="URL to download")
    parser.add_argument("-o", "--output", help="Output file name", default=None)
    parser.add_argument("--max-threads", type=int, default=32,
                        help="Maximum number of threads (default: 32)")
    args = parser.parse_args()

    downloader = AcerumSmartDownloader(args.url, args.output, args.max_threads)
    try:
        downloader.download()
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()