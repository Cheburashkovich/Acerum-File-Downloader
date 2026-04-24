# 🚀 Acerum – Intelligent Multi-Threaded Downloader
Acerum is a smart, multi-threaded file downloader written in Python.
It dramatically increases download speeds by splitting files into chunks and downloading them in parallel threads.
Unlike conventional downloaders, Acerum automatically adapts the number of threads based on the file size and real-time download speed, ensuring optimal performance without manual tuning.

## ✨ Features
* Dynamic thread scaling – starts with 1 thread per 10 MB of file size and adds more threads when per-thread speed drops below 1 MB/s.

* Block-based queue – files are divided into 1 MB blocks, allowing new threads to join at any time without restarting the download.

* Fallback to single-thread – if the server does not support partial requests (Range header), Acerum automatically switches to a standard single-thread download.

* Real-time progress – displays total progress, current speed, number of active threads, and per-thread speed.

* Configurable – set the maximum number of threads and output file name via command-line arguments.

* Temporary safe storage – downloads are assembled in a temporary hidden folder (.acerum_parts) and seamlessly merged after completion.

* Open source – free to use, modify, and distribute.

## ⚡ How it differs from ordinary downloaders
Most downloaders use a fixed number of threads. Acerum is different:

* It calculates initial threads based on file size (1 thread per 10 MB).

* While downloading, it continuously monitors per-thread speed. If the speed of a single thread falls below 1 MB/s, an additional thread is spawned automatically (up to the configured maximum).

* The division into small 1 MB blocks means that new threads can immediately start working without re-downloading already completed parts.

This makes Acerum especially effective on high-latency connections or servers that throttle individual connections.

## 🔧 Requirements
* Python 3.7+

* requests library

Install the dependency with:

**pip install requests**

## 📦 Installation
Clone the repository:

git clone https://github.com/ChipsMaker/Acerum-File-Downloader.git
cd Acerum-File-Downloader

No further build steps are required – the script is ready to run.

## 🛠️ Usage
python acerum_smart.py <URL> [-o OUTPUT] [--max-threads MAX_THREADS]

## Arguments
Argument	Description
URL	Direct link to the file you want to download.
-o, --output	(Optional) Name of the output file. If not provided, the name is taken from the URL.
--max-threads	Maximum number of threads allowed. Default: 32.

## Examples
1. Download a 100 MB test file with default settings:

python acerum_smart.py "http://example.com/file.zip"

Acerum will start with 10 threads (100 MB / 10) and add more if needed.

2. Download a 1 GB file, limiting threads to 20, and save as big.zip:

python acerum_smart.py "http://example.com/bigfile.zip" -o big.zip --max-threads 20

3. Download and specify a full path for the output:

python acerum_smart.py "http://example.com/video.mp4" -o /home/user/Downloads/video.mp4

## Where files are saved
By default, the output file is created in the current working directory (the folder from which you run the script).
You can also specify a full path with the -o argument:

* -o C:\Downloads\movie.mp4 (Windows)

* -o /home/user/Downloads/movie.mp4 (Linux/macOS)

Temporary partial downloads are stored in a hidden folder .acerum_parts and are automatically deleted after the file is assembled.

## 🧪 How it works (briefly)
1. A HEAD request checks the file size and whether the server supports Range requests.

2. If the server supports it, the file is split into 1 MB blocks and placed in a queue.

3. Initial threads are launched. Every 2 seconds the downloader measures the average speed per thread.

4. If speed_per_thread < 1 MB/s and the number of threads is below the maximum, a new worker thread is added.

5. All blocks are downloaded concurrently, and temporary files are finally merged into the output file.

## 📄 License
This project is open source and available under the **MIT License**.
You are free to use, modify, and share it.

Enjoy lightning-fast downloads with Acerum!
