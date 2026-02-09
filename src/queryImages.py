import os
import cv2
import psycopg
import numpy as np
from dotenv import load_dotenv
from argparse import ArgumentParser

# Function to convert binary data to image
def convertBinaryToImage(binary_data):
    # Convert binary to numpy array
    np_array = np.frombuffer(binary_data, dtype=np.uint8)  
    # Decode the numpy array to an image
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)  
    return image

# Function to select and process images from the database
def fetchImagesFromDB(connection, query):
    out_dir = 'outfiles'
    os.makedirs(out_dir, exist_ok=True)
    with connection.cursor() as cursor:
        cursor.execute(query)
        # Fetch all rows from the result
        rows = cursor.fetchall()  
        image_id = 0
        for row in rows:
            image_id += 1
            # Binary image data from the 'image' column
            binary_data = row[0]  
            
            # Convert binary data to image
            image = convertBinaryToImage(binary_data)
            
            if image is not None:
                # Write the image as a file
                cv2.imwrite("{}/queried_image_{}.jpg".format(
                    out_dir, image_id), image)
                print(f"Image with ID {image_id} processed and saved.")
                
                # Wait for a key press to move to the next image
                cv2.waitKey(0)

        # Close the OpenCV windows once all images are processed
        cv2.destroyAllWindows()

# Database connection parameters
load_dotenv(override=True)
dbname = os.getenv('DBNAME')
user = os.getenv('USER')
password = os.getenv('PASSWORD')
host = os.getenv('HOST')
port = os.getenv('PORT')

def main():
    parser = ArgumentParser(description='Script to grab images from road camera db')
    parser.add_argument('query', type=str, help='SQL command to extract image.' \
    'Should be something like: "SELECT image FROM game_camera WHERE . . ."')
    args = parser.parse_args()
    # Connect to the PostgreSQL database
    with psycopg.connect(host=host, port=port, dbname=dbname, user=user, password=password) as conn:
        # Fetch and process images from the database
        fetchImagesFromDB(conn, args.query)


if __name__ == '__main__':
    main()
