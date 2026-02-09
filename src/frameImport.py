import os

class videoSource:
    @staticmethod
    def generateFileList(video_directory_path):
        video_dir = os.path.abspath(video_directory_path)
        # Create a 'snapshot' of files to loop through for analysis
        video_file_list = []
        for dirpath, _, filenames in os.walk(video_dir):
            for filename in filenames:
                if filename.lower().endswith('.mp4'):
                    file_path = os.path.join(dirpath, filename)
                    video_file_list.append(file_path)
        return video_file_list
    
    @staticmethod
    def purgeProcessedImages(video_file_list):
        for file in video_file_list:
            try:
                os.remove(file)
            except FileNotFoundError as e:
                print("File not found: {}".format(file))
                continue
            except Exception as e:
                print('''Error deleting: {}, check directory 
                      permissions'''.format(file))
                continue

