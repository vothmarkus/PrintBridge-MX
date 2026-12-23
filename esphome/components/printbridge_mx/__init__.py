import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import usb_host, socket
DEPENDENCIES = ["esp32","usb_host","wifi"]
AUTO_LOAD = ["socket"]
Bridge = cg.esphome_ns.namespace("printbridge_mx").class_("Bridge",usb_host.USBClient)
CONFIG_SCHEMA = cv.All(
    usb_host.usb_device_schema(Bridge).extend({cv.Required("allowed_ip"): cv.ipv4address}),
    socket.consume_sockets(1,"printbridge_mx",socket.SocketType.TCP_LISTEN),
    socket.consume_sockets(1,"printbridge_mx"),
    socket.consume_sockets(1,"printbridge_mx",socket.SocketType.UDP),
)
async def to_code(config):
    var=await usb_host.register_usb_client(config)
    cg.add(var.set_allowed_ip(str(config["allowed_ip"])))
