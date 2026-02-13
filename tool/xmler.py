import xml.etree.ElementTree as ET

class xmler(object):
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def dict_to_xml(self, d, parent=None, indent=""):
        if parent is None:
            parent = ET.Element("configurations")
            indent = "    "
    
        length = len(d)
        count = 0
        for key, value in d.items():
            count = count + 1
            if isinstance(value, list):
                for item in value:
                    element = ET.Element(key)
                    parent.append(element)
                    dict_to_xml(item, element, indent + "    ")
            elif isinstance(value, dict):
                element = ET.Element(key)
                parent.append(element)
                dict_to_xml(value, element, indent + "    ")
            else:
                element = ET.Element(key)
                element.text = str(value)
                if count == length:
                    element.tail = "\n" + indent[:-4]
                else:
                    element.tail = "\n" + indent
                parent.append(element)
    
        parent.text = "\n" + indent
        parent.tail = "\n" + indent[:-4]
    
        return parent

    def xml_to_dict(self, element):
        d = {}
        for child in element:
            if child.tag in d:
                if not isinstance(d[child.tag], list):
                    d[child.tag] = [d[child.tag]]
                d[child.tag].append(xml_to_dict(child))
            else:
                d[child.tag] = xml_to_dict(child)
        if not d:
            return element.text
        return d
    
    def write_xml_to_file(self, xml_tree, file_path):
        with open(file_path, 'wb') as file:
            file.write(ET.tostring(xml_tree))
    
    def read_xml_from_file(self, file_path):
        tree = ET.parse(file_path)
        return tree.getroot()
