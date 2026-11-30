"""SUMO-native CACC vehicle type."""

from xml.etree.ElementTree import Element


def cacc_vehicle_type(human_type, settings):
    attributes = dict(human_type.attrib)
    attributes.update({name: str(value) for name, value in settings.items()})
    attributes.update(id=f"av_{human_type.attrib['id']}", color="0,180,245")
    return Element("vType", attributes)
