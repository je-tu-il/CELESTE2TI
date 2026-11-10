import tkinter as tk
from tkinter import filedialog, messagebox
import tkinter.ttk as ttk
import os
import sys
from PIL import ImageTk, Image

# Assure-toi que utils est dans le même répertoire
from utils import Renderer, CelesteMap

class LevelEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("Celeste TI - Editor Pro")
        self.root.geometry("1200x800")
        
        self.map_data = CelesteMap()
        self.renderer = None
        self.scale = 4 # Échelle par défaut
        self.master_image = None
        
        # UI
        self.canvas = tk.Canvas(root, bg="#000000", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        
        # Menu pour l'export "Top Qualité"
        menubar = tk.Menu(root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Open", command=self.open_file)
        file_menu.add_command(label="Export High-Res PNG (4x)", command=self.export_high_res_png)
        file_menu.add_command(label="Export SVG Schematic", command=self.export_svg_as_rectangles)
        menubar.add_cascade(label="File", menu=file_menu)
        root.config(menu=menubar)

        # Initialisation Renderer si atlas trouvé
        atlas_path = os.path.join(os.path.dirname(__file__), "../celeste/source/src/gfx/atlas.png")
        if os.path.exists(atlas_path):
            self.renderer = Renderer(atlas_path)

    def rebuild_master_image(self):
        """Reconstruit une image native 1:1 pour une netteté maximale."""
        w, h = self.map_data.width * 8, self.map_data.height * 8
        self.master_image = Image.new("RGBA", (w, h))
        for y in range(self.map_data.height):
            for x in range(self.map_data.width):
                tile_id = self.map_data.get_tile(x, y)
                if tile_id != 0 and self.renderer:
                    img = self.renderer.get_pil_image(tile_id)
                    if img: self.master_image.paste(img, (x * 8, y * 8))

    def export_high_res_png(self):
        """Exportation pixel-perfect haute résolution."""
        path = filedialog.asksaveasfilename(defaultextension=".png")
        if not path or not self.master_image: return
        # On multiplie la taille native par 8 pour un rendu immense et net
        scale = 8
        big_image = self.master_image.resize(
            (self.master_image.width * scale, self.master_image.height * scale), 
            Image.NEAREST
        )
        big_image.save(path)
        messagebox.showinfo("Succès", "Export PNG haute qualité effectué.")

    def export_svg_as_rectangles(self):
        """Export SVG pour une qualité vectorielle infinie (schématique)."""
        path = filedialog.asksaveasfilename(defaultextension=".svg")
        if not path: return
        
        # Génération du code XML SVG
        with open(path, "w") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.map_data.width * 8}" height="{self.map_data.height * 8}">\n')
            for y in range(self.map_data.height):
                for x in range(self.map_data.width):
                    if self.map_data.get_tile(x, y) != 0:
                        f.write(f'  <rect x="{x*8}" y="{y*8}" width="8" height="8" fill="#FFFFFF"/>\n')
            f.write('</svg>')
        messagebox.showinfo("Succès", "Export SVG vectoriel effectué.")

    def open_file(self):
        f = filedialog.askopenfilename()
        if f:
            self.map_data = CelesteMap.load_from_file(f)
            self.rebuild_master_image()
            self.refresh_display()

    def refresh_display(self):
        # Affichage avec zoom propre
        img = self.master_image.resize(
            (self.master_image.width * self.scale, self.master_image.height * self.scale), 
            Image.NEAREST
        )
        self.tk_image = ImageTk.PhotoImage(img)
        self.canvas.create_image(0, 0, image=self.tk_image, anchor="nw")

if __name__ == "__main__":
    root = tk.Tk()
    app = LevelEditor(root)
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        app.open_file() # simplified
    root.mainloop()