# 🍓 CEleste (CELESTE2TI) — Celeste Classic sur TI-84 Plus CE

> **Portage complet de Celeste Classic (Pico-8) pour calculatrices graphiques TI-84 Plus CE et TI-83 Premium CE**, incluant la chaîne de compilation C/C++ (CEdev), l'émulateur CEmu, le pipeline d'extraction de sprites et le binaire exécutable `.8xp`.

---

## 🎯 Vue d'ensemble du Projet

Ce dépôt rassemble l'ensemble des outils nécessaires pour jouer, modder et recompiler le chef-d'œuvre de plateforme de Maddy Thorson & Noel Berry sur calculatrice graphique Texas Instruments :
- **Binaire Prêt à l'Emploi** : `celeste/CELESTE.8xp` (directement transférable sur calculatrice).
- **Processeur Cible** : Zilog eZ80 (48 MHz, mode adressage 24-bit natif).
- **Affichage Graphique** : Écran couleur 320x240 pixels (palette indexée 8-bit gérée via la bibliothèque `graphx`).
- **Chaîne de Cross-Compilation Intégrée** : `CEdev-Windows.zip_extrait/` (compilateur LLVM/Clang adapté pour eZ80).
- **Émulateur Intégré** : `CEmu/` pour tester et déboguer directement sous Windows sans calculatrice physique.

---

## 🏗️ Structure du Dossier

```
CELESTE2TI/
├── celeste/                   # Code source du portage C++
│   ├── source/                # Fichiers sources C++ (.cpp, .h) de la physique et des entités
│   ├── CELESTE.8xp            # Binaire compilé prêt pour la calculatrice
│   └── readme.md              # Guide d'utilisation d'origine
├── CEdev-Windows.zip_extrait/ # Chaîne de compilation CE C Toolchain (make, clang eZ80)
├── CEmu/                      # Émulateur TI-84 Plus CE pour Windows
├── tools/                     # Outils de conversion de sprites et tilesets
├── atlas.png                  # Feuille de sprites (Madeline, fraises, gemmes, fumées)
├── map.bin                    # Données brutes des niveaux (room data Pico-8)
└── README.md                  # Documentation technique complète
```

---

## 🎮 Commandes sur la Calculatrice

| Touche TI | Action en Jeu |
|---|---|
| **Flèches directionnelles** | Déplacer Madeline (gauche, droite, bas pour s'accroupir) |
| **`[2nd]`** | Sauter |
| **`[alpha]`** | Dash (projection multidirectionnelle) |
| **`[clear]`** | Sauvegarder la progression et quitter |
| **`[del]`** | Quitter immédiatement sans sauvegarder |

### Mode Entraînement Speedrun (Practice Mode)
Appuyer sur la touche **`[graph]`** depuis l'écran-titre :
- Affiche le chronomètre de la salle (en blanc) et le record de la salle en frames (en jaune).
- `[y=]` : Revenir à la salle précédente.
- `[graph]` : Passer à la salle suivante.
- `[window]` : Masquer / afficher l'ATH (HUD).
- `[zoom]` : Activer / désactiver le mode Gemskip.

---

## 🚀 Installation sur Calculatrice Physique

1. Télécharger et installer **TI Connect CE** (logiciel officiel Texas Instruments) ou **TiLP**.
2. Connecter votre TI-84 Plus CE ou TI-83 Premium CE en USB.
3. Transférer le fichier `celeste/CELESTE.8xp` vers la calculatrice.
4. **Prérequis C Libraries** : Le jeu nécessite les bibliothèques C standard pour calculatrices TI (`clibs.8xg`). Si elles ne sont pas déjà sur la calculatrice, les transférer également.
5. Sur la calculatrice : appuyer sur `[prgm]`, sélectionner `prgmCELESTE` et valider avec `[enter]`.
   *(Note : Si votre calculatrice dispose d'une version d'OS $\ge 5.5$, le lancement de programmes ASM/C tiers nécessite le lanceur **arTIfiCE**).*

---

## 💻 Test et Émulation sous Windows

Pour tester le jeu immédiatement sur votre ordinateur :
1. Se rendre dans le dossier `CEmu/`.
2. Lancer l'exécutable de l'émulateur.
3. Charger une ROM de TI-84 Plus CE (ou l'image mémoire fournie).
4. Glisser-déposer `celeste/CELESTE.8xp` sur la fenêtre de l'émulateur.

---

## 🤖 Guide de Reprise pour une IA

Si vous devez modder ou recompiler le jeu :
1. **Édition des Niveaux (`map.bin`)** :
   - Le fichier binaire `map.bin` encode la matrice de tuiles (128x32 cases de 8x8 pixels) héritée de Pico-8.
   - Les niveaux peuvent être édités avec un éditeur hexadécimal ou via le convertisseur dans `tools/`.
2. **Compilation avec CEdev** :
   - Ajouter le dossier `CEdev-Windows.zip_extrait/bin` au `PATH`.
   - Dans le dossier `celeste/`, exécuter `make gfx` pour convertir `atlas.png` en structures C de sprites palette-indexés, puis `make` pour générer le binaire `.8xp`.
3. **Optimisation Mémoire eZ80** :
   - La RAM utilisateur de la TI-84 Plus CE est limitée (~150 Ko utilisables en RAM non archivée). Veiller à ne pas faire déborder les buffers de rendu graphique double-buffering.
