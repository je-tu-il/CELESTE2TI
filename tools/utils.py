
import os
import sys
import re
import struct
from PIL import Image, ImageTk

# --- ZX7 compression/decompression ---
def decompress_zx7(data):
    # Minimal ZX7 decompressor
    input_data = bytearray(data)
    output_data = bytearray()
    input_idx = 0
    bit_remaning = 0
    bit_buffer = 0
    
    def read_byte():
        nonlocal input_idx
        if input_idx < len(input_data):
            val = input_data[input_idx]
            input_idx += 1
            return val
        raise IndexError("Unexpected End Of Stream in ZX7 decompression")

    def read_bit():
        nonlocal bit_remaning, bit_buffer
        if bit_remaning == 0:
            bit_buffer = read_byte()
            bit_remaning = 8
        ret = (bit_buffer & 0x80) != 0
        bit_buffer = (bit_buffer << 1) & 0xFF
        bit_remaning -= 1
        return ret

    def read_elias_gamma():
        value = 1
        while not read_bit():
            value = (value << 1) | read_bit()
        return value

    output_data.append(read_byte())
    while input_idx < len(input_data):
        if not read_bit():
            output_data.append(read_byte())
        else:
            length = read_elias_gamma() + 1
            if not read_bit():
                offset = read_byte() + 1
            else:
                offset_hi = read_byte()
                offset = (offset_hi << 8) | read_byte()
            
            current_pos = len(output_data)
            src_pos = current_pos - offset
            for i in range(length):
                if src_pos + i < len(output_data):
                    output_data.append(output_data[src_pos + i])
                else:
                    output_data.append(0)
    return output_data

# --- Map Extraction/Injection ---
MAP_SIZE = 8192

def find_source_file(suggested_path="."):
    # Try to locate emu.cpp
    if os.path.isfile(suggested_path): return suggested_path
    
    candidates = [
        os.path.join(suggested_path, "src", "emu.cpp"),
        os.path.join(suggested_path, "celeste", "source", "src", "emu.cpp"),
        os.path.join(suggested_path, "source", "src", "emu.cpp"),
        "celeste/source/src/emu.cpp"
    ]
    for c in candidates:
        if os.path.exists(c): return os.path.abspath(c)
    return None

def extract_map_from_file(source_path):
    with open(source_path, "r") as f: content = f.read()
    match = re.search(r"const uint8_t tilemap\[.*?\]\s*=\s*\{(.*?)\};", content, re.DOTALL)
    if not match: return None
    
    data_str = re.sub(r"\s+", "", match.group(1))
    byte_strs = data_str.split(",")
    bytes_data = bytearray()
    for s in byte_strs:
        if s: 
            try: bytes_data.append(int(s, 0))
            except: pass
            
    if len(bytes_data) < MAP_SIZE: bytes_data.extend(b'\x00' * (MAP_SIZE - len(bytes_data)))
    return bytes_data[:MAP_SIZE]

def inject_map_to_file(source_path, map_data):
    if len(map_data) != MAP_SIZE: print(f"Warning: Map size mismatch {len(map_data)}")
    
    with open(source_path, "r") as f: content = f.read()
    
    pattern = r"(const uint8_t tilemap\[.*?\]\s*=\s*\{)(.*?)(\};)"
    match = re.search(pattern, content, re.DOTALL)
    if not match: return False
    
    lines = []
    curr = []
    for b in map_data:
        curr.append(f"0x{b:02x}")
        if len(curr) == 16:
            lines.append(", ".join(curr))
            curr = []
    if curr: lines.append(", ".join(curr))
    
    new_data_str = "\n" + ",\n".join(lines) + "\n"
    new_source = content[:match.start(2)] + new_data_str + content[match.end(2):]
    
    with open(source_path, "w") as f: f.write(new_source)
    return True

# --- Renderer (for Editor) ---
class Renderer:
    def __init__(self, atlas_path):
        self.tiles = {}
        self.photo_cache = {}
        try:
            self.atlas = Image.open(atlas_path).convert("RGBA")
            w, h = self.atlas.size
            cols, rows = w // 8, h // 8
            for y in range(rows):
                for x in range(cols):
                    tid = y * cols + x
                    self.tiles[tid] = self.atlas.crop((x*8, y*8, (x+1)*8, (y+1)*8))
        except Exception as e:
            print(f"Failed to load atlas: {e}")

    def get_tile_image(self, tid, scale=1):
        if tid not in self.tiles: return None
        key = (tid, scale)
        if key in self.photo_cache: return self.photo_cache[key]
        
        img = self.tiles[tid]
        if scale != 1:
            img = img.resize((int(8*scale), int(8*scale)), Image.NEAREST)
        
        photo = ImageTk.PhotoImage(img)
        self.photo_cache[key] = photo
        return photo
        
    def get_pil_image(self, tid):
        return self.tiles.get(tid)

# --- Map Structure ---
class CelesteMap:
    def __init__(self, data=None):
        self.width = 128
        self.height = 64
        if data:
            self.data = bytearray(data)
            if len(self.data) < self.width * self.height:
                self.data.extend([0] * (self.width * self.height - len(self.data)))
            elif len(self.data) > self.width * self.height:
                self.data = self.data[:self.width * self.height]
        else:
            self.data = bytearray([0] * (self.width * self.height))

    def get_tile(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.data[y * self.width + x]
        return 0

    def set_tile(self, x, y, tile_id):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.data[y * self.width + x] = tile_id

    def to_bytes(self):
        return self.data

    @staticmethod
    def load_from_file(filepath):
        with open(filepath, "rb") as f:
            data = f.read()
            return CelesteMap(data)

    def save_to_file(self, filepath):
        with open(filepath, "wb") as f:
            f.write(self.data)
