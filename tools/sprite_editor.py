import tkinter as tk
from tkinter import filedialog, messagebox
import tkinter.ttk as ttk
import os
import sys
from PIL import Image, ImageTk, ImageDraw

# Reuse Utils
try:
    from utils import Renderer
except ImportError:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from utils import Renderer

class SpriteEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("Celeste TI Sprite Editor")
        self.root.geometry("800x600")
        self.root.configure(bg="#2b2b2b")
        
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.atlas_path = os.path.join(self.base_dir, "../celeste/source/src/gfx/atlas.png")
        
        # State
        self.atlas_image = None # PIL Image (RGBA)
        self.renderer = None
        self.selected_tile_id = 0
        self.zoom_level = 20 # Pixel editor zoom
        self.current_color = (255, 255, 255, 255) # White
        
        # UI
        self.create_layout()
        
        if os.path.exists(self.atlas_path):
            self.load_atlas()
        else:
            messagebox.showwarning("Warning", "Atlas not found. Please open manually.")

    def create_layout(self):
        # Toolbar
        toolbar = tk.Frame(self.root, bg="#3c3f41", height=40)
        toolbar.pack(side="top", fill="x")
        
        ttk.Button(toolbar, text="📂 Open Atlas", command=self.open_atlas).pack(side="left", padx=5, pady=5)
        ttk.Button(toolbar, text="floppy_disk Save Atlas", command=self.save_atlas).pack(side="left", padx=5, pady=5)
        
        # Main Area
        main_pane = tk.PanedWindow(self.root, orient="horizontal", bg="#2b2b2b")
        main_pane.pack(fill="both", expand=True)
        
        # Left: Sprite Select
        self.left_frame = tk.Frame(main_pane, bg="#444444", width=200)
        main_pane.add(self.left_frame)
        
        tk.Label(self.left_frame, text="Sprites", bg="#444444", fg="white").pack(pady=5)
        
        self.sprite_canvas = tk.Canvas(self.left_frame, bg="#333333")
        self.sprite_scroll = tk.Scrollbar(self.left_frame, orient="vertical", command=self.sprite_canvas.yview)
        self.sprite_canvas.config(yscrollcommand=self.sprite_scroll.set)
        
        self.sprite_scroll.pack(side="right", fill="y")
        self.sprite_canvas.pack(side="left", fill="both", expand=True)
        
        self.sprite_frame = tk.Frame(self.sprite_canvas, bg="#333333")
        self.sprite_canvas.create_window((0, 0), window=self.sprite_frame, anchor="nw")
        self.sprite_frame.bind("<Configure>", lambda e: self.sprite_canvas.configure(scrollregion=self.sprite_canvas.bbox("all")))
        
        # Middle: Editor
        self.editor_frame = tk.Frame(main_pane, bg="#222222")
        main_pane.add(self.editor_frame)
        
        tk.Label(self.editor_frame, text="Pixel Editor", bg="#222222", fg="white").pack(pady=5)
        
        self.pixel_canvas = tk.Canvas(self.editor_frame, bg="black", width=300, height=300)
        self.pixel_canvas.pack(padx=20, pady=20)
        self.pixel_canvas.bind("<Button-1>", self.on_pixel_click)
        self.pixel_canvas.bind("<B1-Motion>", self.on_pixel_drag)
        self.pixel_canvas.bind("<Button-3>", self.on_pixel_erase) # Right click erase
        
        # Right: Tools/Palette
        self.right_frame = tk.Frame(main_pane, bg="#333333", width=150)
        main_pane.add(self.right_frame)
        
        tk.Label(self.right_frame, text="Colors", bg="#333333", fg="white").pack(pady=5)
        
        # Color Palette (Simple fixed palette for now)
        self.colors_frame = tk.Frame(self.right_frame)
        self.colors_frame.pack()
        
        colors = [
            (0,0,0,0), # Transparent
            (255,255,255,255), # White
            (0,0,0,255), # Black
            (194, 195, 199, 255), # Light Grey
            (95, 87, 79, 255), # Dark Grey
            (255, 0, 77, 255), # Red
            (255, 163, 0, 255), # Orange
            (255, 236, 39, 255), # Yellow
            (0, 228, 54, 255), # Green
            (41, 173, 255, 255), # Blue
            (131, 118, 156, 255), # Lavender
            (255, 119, 168, 255), # Pink
            (255, 204, 170, 255) # Peach
        ]
        
        r, c = 0, 0
        for col in colors:
            btn = tk.Button(self.colors_frame, bg='#%02x%02x%02x' % col[:3], width=4, 
                            command=lambda c=col: self.set_color(c))
            if col[3] == 0:
                 btn.config(text="X", bg="gray") # Transparent
            btn.grid(row=r, column=c, padx=2, pady=2)
            c += 1
            if c > 2:
                c = 0 
                r += 1
                
        # Preview
        tk.Label(self.right_frame, text="Preview (1x)", bg="#333333", fg="white").pack(pady=10)
        self.preview_lbl = tk.Label(self.right_frame, bg="black")
        self.preview_lbl.pack()

    def load_atlas(self):
        try:
            self.atlas_image = Image.open(self.atlas_path).convert("RGBA")
            self.refresh_sprite_list()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load atlas: {e}")

    def refresh_sprite_list(self):
        # Clear
        for widget in self.sprite_frame.winfo_children():
            widget.destroy()
            
        w, h = self.atlas_image.size
        cols = w // 8
        rows = h // 8
        
        r, c = 0, 0
        
        self.sprite_thumbs = [] # Cache
        
        for y in range(rows):
            for x in range(cols):
                tid = y * cols + x
                
                # Crop
                sprite = self.atlas_image.crop((x*8, y*8, (x+1)*8, (y+1)*8))
                
                # Resize for visibility
                thumb = sprite.resize((32, 32), Image.NEAREST)
                photo = ImageTk.PhotoImage(thumb)
                self.sprite_thumbs.append(photo)
                
                btn = tk.Label(self.sprite_frame, image=photo, bg="#333333", relief="flat")
                btn.grid(row=r, column=c, padx=1, pady=1)
                
                btn.bind("<Button-1>", lambda e, t=tid: self.select_sprite(t))
                
                c += 1
                if c >= 6:
                    c = 0
                    r += 1

    def select_sprite(self, tid):
        self.selected_tile_id = tid
        self.draw_editor()
        self.update_preview()

    def get_sprite_coords(self, tid):
        w = self.atlas_image.width // 8
        x = (tid % w) * 8
        y = (tid // w) * 8
        return x, y

    def draw_editor(self):
        # Draw the 8x8 pixels of selected sprite on canvas
        self.pixel_canvas.delete("all")
        
        sx, sy = self.get_sprite_coords(self.selected_tile_id)
        sprite = self.atlas_image.crop((sx, sy, sx+8, sy+8))
        
        # Draw grid
        scale = 30 # Big pixels
        self.pixel_canvas.config(width=8*scale, height=8*scale)
        
        pixels = sprite.load()
        
        for y in range(8):
            for x in range(8):
                r, g, b, a = pixels[x, y]
                color = '#%02x%02x%02x' % (r, g, b)
                if a == 0:
                    # Checkertile pattern for transparency
                    color = "gray" if (x+y)%2==0 else "darkgray"
                    
                self.pixel_canvas.create_rectangle(
                    x*scale, y*scale, (x+1)*scale, (y+1)*scale,
                    fill=color, outline="#444444"
                )

    def on_pixel_click(self, event):
        self.modify_pixel(event)

    def on_pixel_drag(self, event):
        self.modify_pixel(event)
        
    def on_pixel_erase(self, event):
        self.modify_pixel(event, erase=True)

    def modify_pixel(self, event, erase=False):
        scale = 30
        x = int(event.x // scale)
        y = int(event.y // scale)
        
        if 0 <= x < 8 and 0 <= y < 8:
            sx, sy = self.get_sprite_coords(self.selected_tile_id)
            
            # Update Image
            color = (0, 0, 0, 0) if erase else self.current_color
            self.atlas_image.putpixel((sx + x, sy + y), color)
            
            # Redraw
            self.draw_editor()
            self.update_preview()

    def update_preview(self):
        sx, sy = self.get_sprite_coords(self.selected_tile_id)
        sprite = self.atlas_image.crop((sx, sy, sx+8, sy+8))
        zoom = sprite.resize((64, 64), Image.NEAREST)
        
        self.preview_photo = ImageTk.PhotoImage(zoom)
        self.preview_lbl.config(image=self.preview_photo)
        
        # Todo: Update the thumbnail in the list (tricky performance wise)

    def set_color(self, color):
        self.current_color = color

    def open_atlas(self):
        path = filedialog.askopenfilename(filetypes=[("PNG Images", "*.png")])
        if path:
            self.atlas_path = path
            self.load_atlas()

    def save_atlas(self):
        try:
            self.atlas_image.save(self.atlas_path)
            messagebox.showinfo("Success", f"Atlas saved to {self.atlas_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SpriteEditor(root)
    root.mainloop()
