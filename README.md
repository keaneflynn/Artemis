# Artemis
**Author**: Keane Flynn\
**Date**: 01/06/2025\
**Contact**: keaneflynn1@gmail.com

![Coyote caught in front of SLPT game camera](https://github.com/SummitLakeNRD/Artemis/blob/main/media/output_example.png)

## Overview
Artemis is an IP camera based game cam program written in python that leverages
the YOLOv9 "Megadetector" model to summarize wildlife findings. This project uses
Reolink IP Cameras that can detect animals and have those files sent via FTP. 
This program will loop through the directory of videos and perform object detection 
on any present files then delete them once completed. This program is capable 
of outputting tabular data to either individal json files or to a PostgreSQL 
database. If the former is selected, images and files will be output under the 
site and datetime filename prefix. If the latter is selected, summarized data 
and images (broken into byte array format) will all be appended to the specified
Postgres database table.

## Hardware
### Compute
This software is capable of running on any modern computer. However, like any 
other software leveraging neural networks, running on dedicated, CUDA-enabled
Nvidia GPUs will speed up processing by at least an order of magnitude. Whether 
the processing is performed on your CPU or GPU is dependent upon if PyTorch was 
installed with GPU backend capabilities; the program will dynamically adapt.

### Video Capture
As stated previously, the camera chosen for our field applications is the 
[Reolink RLC-510A](https://reolink.com/us/product/rlc-510a/) due to its low cost, 
ability to identify animal presence on the edge, and bulk production. To ensure
its seamless functionality with this software, we must configure the camera to 
pass videos via FTP to the compute and database server at SCS in Reno. We will 
apply the following configuration settings:
Login to the camera by entering the IP address into your browser of choice and 
enter the login credentials. Go to settings -> Device -> Stream; select the 
following settings:
#### High Clear 
*Resolution*: 2560\*1440\
*Frame Rate (FPS)*: 4\
*Max Bit Rate (Kbps)*: 1536\
*I-Frame Interval*: 2\
*Encoding Format*: H.265
#### Low Fluent
*Resolution*: 640\*480\
*Frame Rate (FPS)*: 4\
*Max Bit Rate (Kbps)*: 256\
*I-Frame Interval*: 2

*Frame Rate Mode*: Auto\
*Bitrate Mode*: Variable Bitrate

Go to Settings -> Device -> Alarm Settings -> Smart Detection; select the 
following settings:\
*Person*: 50/100\
*Vehicle*: 0/100 (if a site is ever picked with vehicle traffic this can be used)\
*Animal*: 70/100 (good confidence to minimize false positives, adjust as needed)

Go to Settings -> Device -> Info; select the following settings:\
*Camera Name*: <SITENAME>

Go to Settings -> Device -> Surveillance -> Record; select the following settings:\
*Enable Recording*: Enabled\
*Overwrite Recordings*: Overwrite the oldest files\
*Pre-Motion Record*: Enabled\
*Post-Motion Record*: 15 secs\
*Alarm*: select all squares for people and animals checked

Go to Settings -> Device -> Surveillance -> FTP; select the following settings:\
*FTP*: Enable\
*FTP Server*: Enter IP Address of server\
*Port*: 21\
*Anonymous*: Disabled\
*Username*: FTP client username\
*Password*: Corresponding password\
*Transport Mode*: Port (THIS IS IMPORTANT)\
*Don't allow plain unencrytped FTP*: Disabled\
*Remote Directory*: relative/path/to/site/directory\
*Generate subfolder by*: Off\
*Upload*: Video\
*Resolution*: Clear\
*FTP Postpone*: 5 Seconds\
*Overwrite File*: No\
*Max File Size (MB)*: 50\
*Schedule*: All boxes checked for people and animals

Go to Settings -> Network -> Advanced; select the following settings:\
*UPnP*: Enable

## Input & Output
All input parameters can be found using the `python -h` flag 

### Inputs
*Video Directory*: File path to directory where IP cameras FTP to.\
*Model*: File path to Megadetector (or custom) model.\
*Confidence Threshold*: 0-1 decimal value for confidence to flag as detection.\
*GPU Device*: GPUs have device numbers 0-whatever depending upon how many you have,
please select accordingly.\
*Client File*: Path to text file with lines as follows: 
```
{
    "alpha":
    {
        "latitude": 9.99999,
        "longitude": -9.99999,
        "ip_address": "10.10.10.1"
	   },
    "bravo":
    {
        "latitude": 8.88888,
        "longitude": -8.88888,
        "ip_address": "10.10.10.2"
    },
    "charlie":
    {
        "latitude": 7.77777,
        "longitude": -7.77777,
        "ip_address": "10.10.10.3"
    }
}
```
*Output Type*: Default is 'postgres' and will append to database, anything else
entered will output text and image files.\
*Output with Bounding Boxes*: Default is 'no' and images will not have boxes
drawn around detections. 'yes' will draw a box around detections.

### Outputs
*PostgreSQL*: UUID, Datetime, site name, IP Address, class, confidence of inference, 
bounding box coordinates (potentially useful for future training data), latitude, longitude,
and the image encoded into a byte array.\
*Files*: Same tabular data as above written into a json file, but the image is
written to an individual png file with the same filename prefix as the json.

## How To Use
Issue the following command in your terminal to clone the repository:
```
git clone https://github.com/keaneflynn/Artemis.git
```
*Note: There might be an issue with GitHub large file storage (LFS), if that is
the case it might be better to simply download the model from the ![MegaDetector
model zoo](https://microsoft.github.io/CameraTraps/model_zoo/megadetector/)*

You will then need to `cd Artemis/` to change directories into the code 
repository and create a python virtual environment to install the correct 
dependencies.
```
python -m venv ./
```
Then activate the virtual environment:
```
source bin/activate
```
Then install the necessary dependencies for this repository:
```
pip install -r requirements.txt
```
While this program will be run from as a cronjob, it can be tested
by running `python artemis.py -h` to view the necessary positional arguments.
If you would like to run a test video, there is a folder named 'ftp' in .media/
that will emulate how the system will be running on the server with an ftp 
directory.

### Running as Cronjob
We will set the program up to run as a crontab service once every 4 hours. This
 can be done by issuing the following command: `crontab -e`.
From here you will need to set the scheduler and issue the command to run the 
program, it will look something like this:
```
0 */4 * * * /path/to/Artemis/bin/python /path/to/Artemis/artemis.py /path/to/FTP/dir/ /path/to/Artemis/models/model.pt 0.6 1 /path/to/Artemis/src/.clients --output_type postgres --output_with_bounding_boxes no > /path/to/Artemis/errorLogs/output.log 2>&1
```
The last portion of that line in crontab will ensure error output is properly
logged.

## Troubleshooting
This program was written with a fair amount of error handling and will output an
error log when issues arise. This log is generated by default from the enabled 
cronjob and can be found in the following directory location:
`./errorLogs/error_file.log` or `./errorLogs/main_log`. While I have tried to
make this as easy to read for the non-technically inclined, it should point 
you to at least the source of the issue. If you can't figure that out, email 
Keane at the contact email at the top of this document. If you can't figure 
that out, you shouldn't be allowed to have a computer.


