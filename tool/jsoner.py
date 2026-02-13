import json


class Jsoner(object):
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def read_json_file(self, filename):
        with open(filename, 'r') as file:
            data = json.load(file)
        return data

    def write_json_file(self, data, filename):
        with open(filename, 'w') as file:
            json.dump(data, file, indent=4)


jsoner = Jsoner()