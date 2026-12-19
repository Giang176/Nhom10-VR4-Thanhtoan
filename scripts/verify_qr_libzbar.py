"""Tùy chọn Linux: cần Pillow và libzbar; giải mã QR SVG từ lần chạy UAT."""
import ctypes as C, re, argparse
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image,ImageDraw
parser=argparse.ArgumentParser()
parser.add_argument("--input",default="docs/evidence/uat_http")
root=Path(parser.parse_args().input)
xml=ET.parse(root/"qr_success.svg").getroot()
side=int(xml.get("viewBox").split()[-1]); k=10
img=Image.new("L",(side*k,side*k),255); draw=ImageDraw.Draw(img)
for x,y,w,w2 in re.findall(r"M(\d+),(\d+)h(\d+)v1h-(\d+)z",xml.find("{http://www.w3.org/2000/svg}path").get("d")):
 x,y,w,w2=map(int,(x,y,w,w2)); assert w==w2; draw.rectangle((x*k,y*k,(x+w)*k-1,(y+1)*k-1),fill=0)
img.save(root/"qr_success.png")
z=C.CDLL("libzbar.so.0")
def f(name,argtypes,restype):
 a=getattr(z,name);a.argtypes=argtypes;a.restype=restype;return a
P=C.c_void_p; U=C.c_uint; I=C.c_int
scanner=f("zbar_image_scanner_create",[],P)();image=f("zbar_image_create",[],P)()
try:
 f("zbar_image_set_format",[P,C.c_ulong],None)(image,int.from_bytes(b"Y800","little"))
 f("zbar_image_set_size",[P,U,U],None)(image,*img.size)
 data=C.create_string_buffer(img.tobytes())
 f("zbar_image_set_data",[P,P,C.c_ulong,P],None)(image,C.cast(data,P),len(img.tobytes()),None)
 n=f("zbar_scan_image",[P,P],I)(scanner,image);assert n==1,n
 s=f("zbar_image_first_symbol",[P],P)(image); assert s
 raw=f("zbar_symbol_get_data",[P],C.c_char_p)(s).decode("utf-8")
 expected=(root/"qr_payload.txt").read_text(encoding="utf8").rstrip("\n")
 assert raw==expected,(raw,expected)
 (root/"qr_decode.txt").write_text("PASS: libzbar giải mã độc lập PNG raster hóa từ QR SVG HTTP. Payload khớp toàn bộ.\n\n"+raw+"\n",encoding="utf8")
 print("Independent libzbar decode PASS:",raw)
finally:
 f("zbar_image_destroy",[P],None)(image)
 f("zbar_image_scanner_destroy",[P],None)(scanner)
