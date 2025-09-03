# ASorter
**ASorter** — a smart desktop utility that helps you organize files into folders based on type, date, or custom rules. Designed for speed, clarity, and adaptability, it features a folder analyzer, theme switching, and a refined search algorithm to make file management intuitive and efficient.
<div<div style="text-align: center;"><img src="src/assets/dark_theme.png" alt="ASorter UI in Dark Mode" width="500"></div>

## 👨‍💻 Developer Info
Розробник: Artem Kucheriavyi (a.k.a cool_atom)
Версія: 1.0.48.0
Мета: Автоматизувати сортування файлів, покращити навігацію по папках, і надати гнучкий інтерфейс для аналізу вмісту.

## 🆕 What's new in version 1.0.48.0
ASorter, version: 1.048</b>.</p>
Developer: <b>Artem Kucheriavyi (a.k.a cool_atom)</b>.
This program will help you organize files on your computer.
List of changes in <b>version 1.048:</b>
<ul style='list-style-type: none;'>
<li>✅ Added <i>folder analysis</i> tool;</li>
<li>✅ Added the ability to <i>change the theme</i>;</li>
<li>✅ Improved <i>file search algorithm</i> in folders.</li>
</ul>
🛠️ Work on the program is ongoing. Send me your suggestions and together we will improve this powerful sorting tool!

# ⚙️ How ASorter Works
## 📁 Folder Analyzer
ASorter scans the selected directory and builds a structured map of its contents:
- Groups files by extension, size, or creation/modification date
- Detects duplicate files and empty folders
- Offers preview and batch actions (move, delete, archive)
## 🎛️ Sorting Engine
- Uses Python’s built-in sorted() with custom key functions
- Supports sorting by:
- File type
- Date created/modified
- Size thresholds
- User-defined rules via config
## 🎨 Theme Switching
- Light/Dark mode toggle
- Theme state saved locally
- UI adapts instantly without restart

## 🧩 Tech Stack

| Layer         | Technology Used               | Purpose                                               |
|---------------|-------------------------------|-------------------------------------------------------|
| **Backend**       | Python 3.11+                  | Core logic and file system operations                 |
| **GUI**           | PySide6                       | Native desktop interface with theme support           |
| **Automation**    | PowerShell / Python scripts   | Optional CLI tools and startup automation             |
| **Localization**  | Qt Linguist / JSON dictionaries | Multi-language support and dynamic retranslation    |

## 🧠 Design Philosophy
ASorter is built with modularity and clarity in mind:
- Theme-aware components for consistent styling
- Localized UI with dynamic language switching
- Animated transitions for folder analysis and sorting feedback
- Scalable architecture for future plugins (e.g. cloud sync, archive manager)

## 💡 Future Plans
- 🇬🇧 Add English interface
- 🔄 Add the ability to **cancel sorting**
- 🌐 Integration with **cloud synchronization**
- 🔢 Statistical counting of the number of sorted files
- 🧠 File categorization based on artificial intelligence/or **improved algorithm**

## 📬 Feedback & Contributions
ASorter is actively developed. Feel free to open issues, suggest features, or fork the project.
Together, we’ll make this the most elegant sorting tool on your desktop.
