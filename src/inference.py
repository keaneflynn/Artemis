import sys
from torch import cuda, device
from ultralytics import YOLO
from datetime import datetime, timedelta
from cv2 import imencode, putText, rectangle, FONT_HERSHEY_SIMPLEX


class inference:
    def __init__(self, neural_network, model_confidence, processor_id):
        if cuda.is_available():
            #self.proc = processor_id
            self.proc = device("cuda:{}".format(processor_id))
        else:
            self.proc = 'CPU'
        try: 
            self.model = YOLO(neural_network, task='detect')
        except Exception as e:
            print('Error: {}. Incorrect model path or incompatible model'.format(e))
            sys.exit(1)
        self.conf = model_confidence
        self.nmsThreshold = 0.2 # 0-1 value for threshold to stop overlapping detections
        self.classes = self.model.names
        self.color = (0, 255, 255)
        self.font = FONT_HERSHEY_SIMPLEX

    def boundingBox(self, frame, pred, conf, box, box_arg):
        # Add bounding box and label if argument is set 
        # in argparser
        if box_arg == 'yes':
            label = "%s" % (pred + ": " + str(round(conf, 2)))
            putText(frame, label, (round(box[0]), round(box[1]) - 10), 
                    self.font, 1, self.color, 1) 
            rectangle(frame, (round(box[0]), round(box[1])), 
                     (round(box[2]), round(box[3])), self.color, 2)
            return frame
        else:
            return frame
        
    def updateDatetime(self, filename, counter, fps):
        # Create accurate datetime for each frame based on 
        # elapsed time from start of the video using video fps
        # and frame counter from main loop
        increment_sec = counter / fps
        date_raw = filename.split('/')[-1].split('_')[2].split('.')[0]
        date_time = datetime.strptime(date_raw, '%Y%m%d%H%M%S')
        full_date_time = date_time + timedelta(seconds = increment_sec)
        return full_date_time

    def detection(self, frame, file, counter, fps):
        # Perform primary detection and store info to update for max 
        # confidence detection throughout life of tracked object
        self.detections = {}
        results = self.model.track(frame, conf=self.conf, iou=self.nmsThreshold, 
                                   device=self.proc, verbose=False, persist=True, 
                                   tracker='botsort.yaml', show=False)
        date_time = self.updateDatetime(file, counter, fps)
        for det in results:
            if det.boxes.id is None:
                continue
            # Convert object types from weird tensors to list
            idx = det.boxes.id.tolist()
            boxes = det.boxes.xyxy.tolist()
            confs = det.boxes.conf.tolist()
            det_classes = det.boxes.cls.tolist()
            for id, box, conf, det_class in zip(idx, boxes, confs, det_classes):
                id = int(id)
                det_class = self.classes[int(det_class)]
                self.detections[str(id)] = {
                    'datetime': date_time,
                    'box': box,
                    'conf': conf,
                    'class': det_class,
                    'filename': file,
                    'image': frame
                }

    def updateDetection(self, dictionary, box_arg):
        for key, values in self.detections.items():
            try:
                # Case when frame has higher confidence detection
                # of an individual compared to previously
                if values['conf'] > dictionary[key]['conf']:
                    frame = self.boundingBox(values['image'], values['class'], 
                                             values['conf'], values['box'], 
                                             box_arg)
                    dictionary[key] = {
                        'datetime': values['datetime'],
                        'box': values['box'],
                        'conf': values['conf'],
                        'class': values['class'],
                        'filename': values['filename'],
                        'image': imencode('.jpg', frame)[1].tobytes()
                    }
                else:
                    continue
            # Catch error when a new id (n+1 tracked object) 
            # is introduced into the video frame
            except KeyError:
                frame = self.boundingBox(values['image'], values['class'], 
                                         values['conf'], values['box'], 
                                         box_arg)
                dictionary[key] = {
                        'datetime': values['datetime'],
                        'box': values['box'],
                        'conf': values['conf'],
                        'class': values['class'],
                        'filename': values['filename'],
                        'image': imencode('.jpg', frame)[1].tobytes()
                    }
            except Exception as e:
                print("Unknown error in dictionary update: {}".format(e))
                sys.exit(1)
        return dictionary
    
