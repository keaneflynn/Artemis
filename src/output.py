import os
import cv2
import sys
import json
import psycopg
import numpy as np
from uuid import uuid4
from datetime import datetime
from dotenv import load_dotenv


class outputFiles:
    def __init__(self, conf_threshold, client_file):
        self.output = os.path.abspath(os.path.join('output'))
        os.makedirs(self.output, exist_ok=True)
        self.conf = conf_threshold
        self.color = (0, 255, 255)
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        with open(client_file) as file:
            self.client_file = json.load(file)

    def imageOut(self, video_dict):
        for _, value in video_dict.items():
            try:
                site = value['filename'].split('/')[-1].split('_')[0]
                date_time = datetime.strftime(value['datetime'], 
                                              '%Y-%m-%d_%H-%M-%S-%f')
                file = site + '_' + date_time + '.png'
                filename = os.path.join(self.output, file)
                bytea_frame = value['image']
                # Convert to numpy array
                np_array = np.frombuffer(bytea_frame, dtype=np.uint8)  
                # Decode the numpy array to an image
                frame = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
                cv2.imwrite(filename, frame)
            # Catch exception when no detections 
            # are made in provided videos
            except KeyError:
                continue
            except Exception as e:
                print('Unknown exception caught during image creation: {}'.format(e))

    def jsonOut(self, video_dict):
        # Loop through dictionary items from each stored image
        # and format to list for ease to json conversion
        for _, value in video_dict.items():
            try:
                site = value['filename'].split('/')[-1].split('_')[0]
                # Format datetime from dictionary entry
                date_time = datetime.strftime(value['datetime'], 
                                              '%Y-%m-%d_%H-%M-%S-%f')
                # Generate filenames for json and image path
                image_filename = site + '_' + date_time + '.png'
                image_path = os.path.join(self.output, image_filename)
                json_filename = site + '_' + date_time + '.json'
                filename = os.path.join(self.output, json_filename)
                # Serialize data to json format
                json_data = {
                    'datetime': date_time,
                    'site': site,
                    'ip_address': self.client_file[site]['ip_address'],
                    'class': value['class'],
                    'confidence': value['conf'],
                    'x1': value['box'][0],
                    'x2': value['box'][1],
                    'y1': value['box'][2],
                    'y2': value['box'][3],
                    'latitude': self.client_file[site]['latitude'],
                    'longitude': self.client_file[site]['longitude'],
                    'image_path': image_path
                }
                # Write to json file
                with open("{}".format(filename), 'w') as f:
                    json.dump(json_data, f)
            # Catch exception when no detections are made in provided videos
            except KeyError:
                continue
            except Exception as e:
                print('Unknown exception caught during json write: {}'.format(e))


class outputDatabase:        
    def __init__(self, conf_threshold, client_file):
        self.conf = conf_threshold
        self.color = (0, 255, 255)
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        with open(client_file) as file:
            self.client_file = json.load(file)
        load_dotenv(override=True) # Load in db creds from .env file
    
    def videoInfo(self, video_dict):
        self.sql_list = []
        for _, value in video_dict.items():
            try:
                site = value['filename'].split('/')[-1].split('_')[0]
                date_time = value['datetime']
                # Gather network client info from supplemental .client file
                lat = self.client_file[site]['latitude']
                long = self.client_file[site]['longitude']
                ip = self.client_file[site]['ip_address']
                temp_list = [uuid4(), date_time, site, ip, value['class'], value['conf'], 
                             value['box'][0], value['box'][1], value['box'][2], 
                             value['box'][3], lat, long, value['image']]
                # append to format for psycopg .executemany() method
                self.sql_list.append(tuple(temp_list))
            # Catch exception when no detections 
            # are made in provided videos 
            except KeyError:
                continue
            except Exception as e:
                print('Unknown exception caught: {}'.format(e))

    def postgresAppend(self):
        # Conditional formating of image and converting to byte array
        if self.sql_list:
            try:
                with psycopg.connect(
                    dbname=os.getenv('DBNAME'), 
                    user=os.getenv('USER'),
                    password=os.getenv('PASSWORD'),
                    host=os.getenv('HOST'),
                    port=os.getenv('PORT')) as conn:
                    # Open a cursor to perform database operations
                    with conn.cursor() as cur:
                        # Pass data to fill query placeholders and let Psycopg perform
                        # the correct conversion 
                        cur.executemany(
                            """INSERT INTO game_camera
                            (uuid, datetime, site, ip_address, class, confidence, x1, 
                            y1, x2, y2, latitude, longitude, image) VALUES 
                            (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                            self.sql_list)
                        # Make the changes to the database persistent
                        conn.commit()
                        cur.close()
                        conn.close()
            except psycopg.OperationalError as e:
                print("""OperationError, cannot connect to postgres DB
                      Please check connection credentials.
                      Error: {}""".format(e))
                sys.exit(1)
        else:
            pass        
