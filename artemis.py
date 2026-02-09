from os import remove
import cv2
from argparse import ArgumentParser
from src.inference import inference
from src.frameImport import videoSource
from src.output import outputFiles, outputDatabase


def main():
    # Main arguments included in command line execution of program,
    # useful for running program from a systemd service file.
    parser = ArgumentParser(description='Artemis AI program for SLPT wildlife detection')
    parser.add_argument('video_directory', type=str, help='/path/to/ftp/directory')
    parser.add_argument('model', type=str, help='Provide/path/to/megadetector/model.pt')
    parser.add_argument('conf_threshold', type=float, default=0.5, 
                        help='Confidence value for positive detection')
    parser.add_argument('gpu_device', type=str, 
                        help='Select GPU number (will be 0-7 for Lambda server)')
    parser.add_argument('client_file', type=str, help='path/to/client/file.txt')
    parser.add_argument('--output_type', type=str, default='postgres', 
                        help='output to postgres or text and image files')
    parser.add_argument('--output_with_bounding_boxes', type=str, default='no', 
                        help='yes or no to add bounding boxes to image output')
    args = parser.parse_args()

    # Initialize input parameters for the main processing loop
    file_list = videoSource.generateFileList(args.video_directory)
    inf = inference(args.model, args.conf_threshold, args.gpu_device)
    if args.output_type == 'postgres':
        output = outputDatabase(args.conf_threshold, args.client_file)
    else:
        output = outputFiles(args.conf_threshold, args.client_file)

    # Initialize dictionary to store frame with 'best' detection
    cache_dict = {
        '1': { # Starting ID 1 to be overwritten by first detection
            'datetime': None,
            'box': None,
            'conf': 0, # any positive detection starts overwrite
            'class': None,
            'image': None
        }}

    # Loop through 'snapshot' of FTP files from game cameras
    # Eliminates chance of incoming video during processing 
    # looping being deleted at the end
    for file in file_list:

        # Imports frame from video source queue and get FPS
        capture_feed = cv2.VideoCapture(file)
        fps = capture_feed.get(cv2.CAP_PROP_FPS)
        counter = 0

        # Break current iteration if video file won't open
        if not capture_feed.isOpened():
            print("Error: video file {} is likely corrupt".format(file))
            continue

        while True:
            # Grab frame from file video feed
            counter += 1
            _, frame = capture_feed.read()

            # Pass to next video file when frame loop broken
            if frame is None:
                break

            # Performs object detection to detect and track 
            # animals, people, and vehicles and writes info to 
            # temporary dictionary
            inf.detection(frame, file, counter, fps)
            
            # Check results against previous 'best' detections based
            # on confidence values of a given tracked individual
            cache_dict = inf.updateDetection(cache_dict, 
                                             args.output_with_bounding_boxes)

        capture_feed.release()
    
    # Append dictionary values and relevant information at the end 
    # of video loop to either postgres or json file output
    if args.output_type == 'postgres':
        output.videoInfo(cache_dict)    
        output.postgresAppend()
    else:
        output.imageOut(cache_dict)
        output.jsonOut(cache_dict)    
        
    # Delete 'snapshot' of files at end of loop, uncomment in prod
    #for file in file_list:
    #    remove(file)


if __name__ == '__main__':
    main()
