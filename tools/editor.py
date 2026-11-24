import tkinter as tk
from tkinter import filedialog, messagebox
import tkinter.ttk as ttk
import os
import sys

# Import from local consolidated modules
from utils import Renderer, CelesteMap
# TI83F and ZX7 are no longer strictly needed for Editor if we just load .bin
# But if needed, we can implement minimal versions or removing them if unused.
# Editor uses CelesteMap.load_from_file which reads raw bytes.
# It doesn't use TI83F or ZX7 anymore for the main flow (since we use Decompiler for that).

from PIL import ImageTk, Image
import copy
import threading

class History:
    def __init__(self, initial_state):
        self.undo_stack = [initial_state]
        self.redo_stack = []
        self.max_depth = 50

    def push(self, state):
        # Deep copy state (bytearray)
        self.undo_stack.append(bytearray(state))
        if len(self.undo_stack) > self.max_depth:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def undo(self):
        if len(self.undo_stack) > 1:
            current = self.undo_stack.pop()
            self.redo_stack.append(current)
            return bytearray(self.undo_stack[-1])
        return None

    def redo(self):
        if self.redo_stack:
            state = self.redo_stack.pop()
            self.undo_stack.append(state)
            return bytearray(state)
        return None

class LevelEditor:
    def __init__(self, root):
        print("DEBUG: Editor v1.3 Launched - Clean structure")
        self.root = root
        self.root.title("Celeste TI · Éditeur de niveaux")
        self.root.geometry("1200x800")
        
        # Style
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.root.configure(bg="#2b2b2b")
        
        # Paths
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        # Path to atlas relative to tools/
        self.atlas_path = os.path.join(self.base_dir, "../celeste/source/src/gfx/atlas.png")
        
        # Data
        self.map_data = CelesteMap()
        # Keep original copy for "Reset Room" feature
        self.original_map_data = None 
        
        self.renderer = None
        self.scale = 3 
        self.selected_tile = 1 
        self.show_grid = True
        self.history = History(self.map_data.to_bytes())
        
        self.master_image = None # Cache for 1x map image
        self.tk_image = None # Cache for displayed PhotoImage
        
        # UI Components
        self.create_menu()
        self.create_layout()
        
        # Initialize Renderer
        if os.path.exists(self.atlas_path):
            self.renderer = Renderer(self.atlas_path)
            self.load_tile_palette()
        else:
            messagebox.showerror("Error", f"Atlas not found at {self.atlas_path}")

        # Initial Draw
        self.draw_map()

    def create_menu(self):
        menubar = tk.Menu(self.root, bg="#2b2b2b", fg="white")
        
        file_menu = tk.Menu(menubar, tearoff=0, bg="#2b2b2b", fg="white")
        file_menu.add_command(label="Open", command=self.open_file)
        file_menu.add_command(label="Import from emu.cpp", command=self.import_from_cpp)
        file_menu.add_separator()
        file_menu.add_command(label="Save As...", command=self.save_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        
        edit_menu = tk.Menu(menubar, tearoff=0, bg="#2b2b2b", fg="white")
        edit_menu.add_command(label="Undo (Ctrl+Z)", command=self.undo)
        edit_menu.add_command(label="Redo (Ctrl+Y)", command=self.redo)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        
        view_menu = tk.Menu(menubar, tearoff=0, bg="#2b2b2b", fg="white")
        view_menu.add_checkbutton(label="Show Grid", command=self.toggle_grid)
        menubar.add_cascade(label="View", menu=view_menu)
        
        self.root.config(menu=menubar)
        
        self.root.bind("<Control-z>", lambda e: self.undo())
        self.root.bind("<Control-y>", lambda e: self.redo())

    def create_layout(self):
        # Toolbar
        self.toolbar = tk.Frame(self.root, bg="#3c3f41", height=40)
        self.toolbar.pack(side="top", fill="x")
        
        btn_open = ttk.Button(self.toolbar, text="Ouvrir", command=self.open_file)
        btn_open.pack(side="left", padx=5, pady=5)
        
        btn_save = ttk.Button(self.toolbar, text="Enregistrer", command=self.save_file)
        btn_save.pack(side="left", padx=5, pady=5)
        
        ttk.Separator(self.toolbar, orient="vertical").pack(side="left", padx=5, fill="y")
        
        btn_undo = ttk.Button(self.toolbar, text="Annuler", command=self.undo)
        btn_undo.pack(side="left", padx=5, pady=5)
        
        ttk.Separator(self.toolbar, orient="vertical").pack(side="left", padx=5, fill="y")
        
        btn_zoom_in = ttk.Button(self.toolbar, text="Zoom +", command=self.zoom_in)
        btn_zoom_in.pack(side="left", padx=5, pady=5)
        
        ttk.Separator(self.toolbar, orient="vertical").pack(side="left", padx=5, fill="y")
        
        btn_zoom_in = ttk.Button(self.toolbar, text="Zoom +", command=self.zoom_in)
        btn_zoom_in.pack(side="left", padx=5, pady=5)
        
        btn_zoom_out = ttk.Button(self.toolbar, text="Zoom −", command=self.zoom_out)
        btn_zoom_out.pack(side="left", padx=5, pady=5)

        ttk.Separator(self.toolbar, orient="vertical").pack(side="left", padx=5, fill="y")
        
        btn_reset = ttk.Button(self.toolbar, text="Réinitialiser la salle", command=self.reset_current_room)
        btn_reset.pack(side="left", padx=5, pady=5)
        self.sidebar = tk.Frame(self.root, width=250, bg="#f0f0f0")
        self.sidebar.pack(side="right", fill="y", expand=False)
        
        # Main Canvas Area
        self.canvas_frame = tk.Frame(self.root, bg="#333333")
        self.canvas_frame.pack(side="left", fill="both", expand=True)
        
        self.v_scroll = tk.Scrollbar(self.canvas_frame, orient="vertical")
        self.h_scroll = tk.Scrollbar(self.canvas_frame, orient="horizontal")
        
        self.canvas = tk.Canvas(self.canvas_frame, bg="#000000",
                                xscrollcommand=self.h_scroll.set,
                                yscrollcommand=self.v_scroll.set)
        
        self.v_scroll.config(command=self.canvas.yview)
        self.h_scroll.config(command=self.canvas.xview)
        
        self.v_scroll.pack(side="right", fill="y")
        self.h_scroll.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        
        # Bindings
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<Button-3>", self.on_right_click) # Erase
        
        # Navigation Bindings
        self.canvas.bind("<Double-Button-1>", self.on_double_click)
        
        # Windows Mouse Wheel
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)
        self.canvas.bind("<Shift-MouseWheel>", self.on_shift_mouse_wheel)
        self.canvas.bind("<Control-MouseWheel>", self.on_ctrl_mouse_wheel)
        
        # Linux Mouse Wheel (Button 4/5) - just in case
        self.canvas.bind("<Button-4>", lambda e: self.on_mouse_wheel(e, 1))
        self.canvas.bind("<Button-5>", lambda e: self.on_mouse_wheel(e, -1))

        # Palette Area
        tk.Label(self.sidebar, text="Palette de tuiles", font=("Arial", 12, "bold")).pack(pady=5)
        
        self.palette_canvas = tk.Canvas(self.sidebar, bg="white")
        self.palette_scrollbar = tk.Scrollbar(self.sidebar, orient="vertical", command=self.palette_canvas.yview)
        self.palette_canvas.config(yscrollcommand=self.palette_scrollbar.set)
        
        self.palette_scrollbar.pack(side="right", fill="y")
        self.palette_canvas.pack(side="left", fill="both", expand=True)
        
        self.palette_frame = tk.Frame(self.palette_canvas)
        self.palette_canvas.create_window((0, 0), window=self.palette_frame, anchor="nw")
        
        self.palette_frame.bind("<Configure>", lambda e: self.palette_canvas.configure(scrollregion=self.palette_canvas.bbox("all")))

        # Bind MouseWheel for Palette
        # We need to bind to canvas and frame, and maybe even the labels?
        # Canvas binding usually enough if it has focus, but hovering is better.
        def _on_palette_mousewheel(event):
            self.palette_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            return "break"
            
        self.palette_canvas.bind("<MouseWheel>", _on_palette_mousewheel)
        self.sidebar.bind("<MouseWheel>", _on_palette_mousewheel)

    def load_tile_palette(self):
        # Display all tiles from renderer
        # Grid layout for palette
        row = 0
        col = 0
        max_cols = 4
        
        self.palette_images = [] # Keep references
        
        for tile_id in sorted(self.renderer.tiles.keys()):
            img = self.renderer.tiles[tile_id]
            # Resize for palette visibility
            img_resized = img.resize((32, 32), Image.NEAREST)
            photo = ImageTk.PhotoImage(img_resized)
            self.palette_images.append(photo)
            # Using label as button for better image support
            lbl = tk.Label(self.palette_frame, image=photo, bg="white", relief="flat", borderwidth=2)
            lbl.grid(row=row, column=col, padx=2, pady=2)
            lbl.bind("<Button-1>", lambda e, t=tile_id: self.select_tile(t))
            
            # Store widget reference to update usage later
            if not hasattr(self, "palette_labels"): self.palette_labels = {}
            self.palette_labels[tile_id] = lbl
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1

    def select_tile(self, tile_id):
        # Update UI highlight
        if hasattr(self, "palette_labels"):
            # Reset old selection
            if self.selected_tile in self.palette_labels:
                self.palette_labels[self.selected_tile].config(bg="white", relief="flat")
            
            # Set new selection
            if tile_id in self.palette_labels:
                self.palette_labels[tile_id].config(bg="#007acc", relief="solid") # Blue border

        self.selected_tile = tile_id

    def on_mouse_wheel(self, event, delta=None):
        if delta is None:
            delta = event.delta
            
        # Standard Scroll (Vertical)
        if delta > 0:
            self.canvas.yview_scroll(-1, "units")
        else:
            self.canvas.yview_scroll(1, "units")
            
    def on_shift_mouse_wheel(self, event):
        # Horizontal Scroll
        if event.delta > 0:
            self.canvas.xview_scroll(-1, "units")
        else:
            self.canvas.xview_scroll(1, "units")

    def on_ctrl_mouse_wheel(self, event):
        # Zoom
        if event.delta > 0:
            self.zoom_in()
        else:
            self.zoom_out()

    def on_double_click(self, event):
        # Focus on Room
        # Room size is 16x16 tiles = 128x128 pixels (unscaled)
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        
        tile_x = int(canvas_x // (8 * self.scale))
        tile_y = int(canvas_y // (8 * self.scale))
        
        # Determine Room Coordinates (in tiles)
        room_x = (tile_x // 16) * 16
        room_y = (tile_y // 16) * 16
        
        # Auto Zoom to fit room comfortably? 
        # Target scale: High enough to see details
        target_scale = 5 # Good zoom level
        if self.scale < target_scale:
            self.scale = target_scale
            self.refresh_display()
            
        # Scroll to center the room
        # Calculate pixel position of room top-left in NEW scale
        room_px_x = room_x * 8 * self.scale
        room_px_y = room_y * 8 * self.scale
        
        # Center functionality requires math with canvas size
        # Simplest is 'moveto', but it takes fraction (0.0 - 1.0)
        
        total_w = self.map_data.width * 8 * self.scale
        total_h = self.map_data.height * 8 * self.scale
        
        if total_w > 0 and total_h > 0:
            self.canvas.xview_moveto(room_px_x / total_w)
            self.canvas.yview_moveto(room_px_y / total_h)
            
    def reset_current_room(self):
        # Revert the 16x16 room under the mouse (or center of screen) to original state
        if not self.original_map_data:
            messagebox.showinfo("Info", "No original state available (map was just created or history lost).")
            return

        # Ask user for confirmation
        if not messagebox.askyesno("Confirm Reset", "Reset this room to its state when the file was loaded?"):
             return
             
        # Find which room is roughly in focus? 
        # Using top-left of view is safest valid approach, or center.
        # Let's say: Center of current view
        # We need to query scroll position
        x_start, x_end = self.canvas.xview()
        y_start, y_end = self.canvas.yview()
        
        # View mid-point fraction
        x_mid = (x_start + x_end) / 2
        y_mid = (y_start + y_end) / 2
        
        # Convert to Tile Coords
        # Total tiles W = 128, H = 64
        center_tile_x = int(x_mid * 128)
        center_tile_y = int(y_mid * 64)
        
        room_start_x = (center_tile_x // 16) * 16
        room_start_y = (center_tile_y // 16) * 16
        
        # Restore data
        changed = False
        for y in range(16):
            for x in range(16):
                tx = room_start_x + x
                ty = room_start_y + y
                
                # Get original byte
                # Since original_map_data is likely a CelesteMap or bytearray
                # If it's a CelesteMap object:
                try:
                    orig_tile = self.original_map_data.get_tile(tx, ty)
                    curr_tile = self.map_data.get_tile(tx, ty)
                    if orig_tile != curr_tile:
                        self.map_data.set_tile(tx, ty, orig_tile)
                        changed = True
                except:
                    pass
        
        if changed:
            self.history.push(self.map_data.to_bytes())
            self.rebuild_master_image()
            self.refresh_display()
            print(f"Room at ({room_start_x}, {room_start_y}) reset.")

    def zoom_in(self):
        self.scale += 1
        self.refresh_display()
        
    def zoom_out(self):
        if self.scale > 1:
            self.scale -= 1
            self.refresh_display()

    def rebuild_master_image(self):
        """Reconstructs the full 1x map image from data. Slow, use sparingly."""
        if not self.map_data:
            return
            
        w, h = self.map_data.width * 8, self.map_data.height * 8
        self.master_image = Image.new("RGBA", (w, h))
        
        for y in range(self.map_data.height):
            for x in range(self.map_data.width):
                tile_id = self.map_data.get_tile(x, y)
                if tile_id != 0:
                    tile_img = self.renderer.get_pil_image(tile_id)
                    if tile_img:
                        self.master_image.paste(tile_img, (x * 8, y * 8))
        
    def refresh_display(self):
        """Redraws the canvas using the master image and current scale."""
        if not self.master_image:
            self.rebuild_master_image()

        if self.master_image:
            w, h = self.master_image.size
            new_w, new_h = w * self.scale, h * self.scale
            
            # Resize
            resized = self.master_image.resize((new_w, new_h), Image.NEAREST)
            self.tk_image = ImageTk.PhotoImage(resized)
            
            self.canvas.delete("all")
            self.canvas.config(scrollregion=(0, 0, new_w, new_h))
            self.canvas.create_image(0, 0, image=self.tk_image, anchor="nw")
            
            if self.show_grid:
                self.draw_grid(new_w, new_h)

        # Draw room boundaries
        self.draw_boundaries(0, 0)

    def draw_map(self):
        # Backward compatibility / Initial call
        self.refresh_display()

    def draw_grid(self, w, h):
        # Draw grid lines for rooms (16x16 tiles = 128x128 pixels native, magnified by scale)
        # Room size in tiles is 16x16.
        # Scaled Tile size is 8 * scale
        
        room_w_px = 16 * 8 * self.scale
        room_h_px = 16 * 8 * self.scale
        
        for x in range(0, w, room_w_px):
            self.canvas.create_line(x, 0, x, h, fill="#444444", dash=(2, 2))
        
        for y in range(0, h, room_h_px):
            self.canvas.create_line(0, y, w, 0, fill="#444444", dash=(2, 2))

    def draw_boundaries(self, w, h):
        # Draw stronger lines between rooms? Already done in grid.
        pass

    def on_click(self, event):
        self.modify_tile(event)

    def on_drag(self, event):
        self.modify_tile(event)
        
    def on_right_click(self, event):
        self.modify_tile(event, tile_id=0) # Erase

    def update_tile_visual(self, tile_x, tile_y, tile_id):
        """Optimized update for a single tile"""
        if not self.master_image:
            return
            
        # Update master image (1x)
        if tile_id == 0:
            # Clear rect (draw black)
            draw = Image.new("RGBA", (8, 8), (0, 0, 0, 255))
            self.master_image.paste(draw, (tile_x * 8, tile_y * 8))
        else:
            img = self.renderer.get_pil_image(tile_id)
            if img:
                self.master_image.paste(img, (tile_x * 8, tile_y * 8))
        
        # Update Canvas (Scaled)
        if tile_id == 0:
            self.canvas.create_rectangle(
                tile_x * 8 * self.scale, 
                tile_y * 8 * self.scale,
                (tile_x + 1) * 8 * self.scale, 
                (tile_y + 1) * 8 * self.scale,
                fill="black", outline=""
            )
        else:
            img = self.renderer.get_tile_image(tile_id, scale=self.scale)
            # Renderer now caches images, so we don't need to hold a reference here manually
            
            self.canvas.create_image(
                tile_x * 8 * self.scale, 
                tile_y * 8 * self.scale, 
                image=img, anchor="nw"
            )

    def modify_tile(self, event, tile_id=None):
        # Get coordinates
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        
        tile_x = int(canvas_x // (8 * self.scale))
        tile_y = int(canvas_y // (8 * self.scale))
        
        # Bounds check
        if tile_x < 0 or tile_x >= self.map_data.width or tile_y < 0 or tile_y >= self.map_data.height:
            return
            
        if tile_id is None:
            tile_id = self.selected_tile
            
        current = self.map_data.get_tile(tile_x, tile_y)
        if current != tile_id:
            self.map_data.set_tile(tile_x, tile_y, tile_id)
            self.record_history_debounced()
            
            # Optimized visual update
            self.update_tile_visual(tile_x, tile_y, tile_id)

    def toggle_grid(self):
        self.show_grid = not self.show_grid
        self.refresh_display()

    def undo(self):
        new_state = self.history.undo()
        if new_state:
            self.map_data = CelesteMap(new_state)
            self.rebuild_master_image()
            self.refresh_display()

    def redo(self):
        new_state = self.history.redo()
        if new_state:
            self.map_data = CelesteMap(new_state)
            self.rebuild_master_image()
            self.refresh_display()

    def record_history_debounced(self):
        # Todo: debouncing dragging (only push on mouse up)
        # For now, pushing on every click works for single clicks
        # Bound mouse release to push?
        pass

    def on_click(self, event):
        self.modify_tile(event)
        self.history.push(self.map_data.to_bytes())

    def on_drag(self, event):
        self.modify_tile(event)
        # We push history only on release ideally. 
        # But Tkinter bindings... let's push separately or rely on 'ButtonRelease-1'
        
    def _capture_original_state(self):
        # Deep copy of current map data
        if self.map_data:
             # CelesteMap is mutable, so we need a fresh copy
             self.original_map_data = CelesteMap(self.map_data.to_bytes())

    def open_file(self):
        filepath = filedialog.askopenfilename(filetypes=[("Map Data", "*.bin"), ("All Files", "*.*")])
        if not filepath:
            return

        print(f"DEBUG: Opening file: {filepath}")
        self.root.update()
        
        try:
            # Simple binary load
            self.map_data = CelesteMap.load_from_file(filepath)
            self._capture_original_state()
            self.rebuild_master_image()
            self.refresh_display()
            messagebox.showinfo("Success", f"Loaded map data from {filepath}")
            
        except Exception as e:
            print(f"ERROR: {e}")
            messagebox.showerror("Error", f"Failed to load map: {e}")

    def _finish_load(self, win, title, msg):
        pass # Removed

    def _update_ui_after_load(self, win, title, msg):
        pass # Removed

    def import_from_cpp(self):
        # Determine path to emu.cpp
        # relative to editor.py: ../../CEleste-master/src/emu.cpp
        cpp_path = os.path.join(self.base_dir, "../../CEleste-master/src/emu.cpp")
        if not os.path.exists(cpp_path):
            cpp_path = filedialog.askopenfilename(title="Select emu.cpp", filetypes=[("C++ Source", "*.cpp")])
            
        if cpp_path and os.path.exists(cpp_path):
            try:
                # Reuse extraction logic
                with open(cpp_path, "r") as f:
                    content = f.read()
                import re
                match = re.search(r"const uint8_t tilemap\[.*?\] = \{(.*?)\};", content, re.DOTALL)
                if match:
                    data_str = match.group(1).replace("\n", "").replace(" ", "")
                    byte_strs = data_str.split(",")
                    bytes_data = bytearray()
                    for s in byte_strs:
                        if s.strip():
                            bytes_data.append(int(s.strip(), 16))
                    
                    self.map_data = CelesteMap(bytes_data)
                    self._capture_original_state()
                    self.draw_map()
                    messagebox.showinfo("Success", "Imported map from emu.cpp")
                else:
                    messagebox.showerror("Error", "Could not find tilemap array in emu.cpp")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import: {e}")

    def save_file(self):
        filepath = filedialog.asksaveasfilename(defaultextension=".bin", filetypes=[("Binary Map", "*.bin")])
        if filepath:
            try:
                self.map_data.save_to_file(filepath)
                messagebox.showinfo("Success", f"Saved to {filepath}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = LevelEditor(root)
    root.mainloop()
