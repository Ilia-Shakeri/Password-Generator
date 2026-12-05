# Password Generator  

A user-friendly Python application for generating strong and secure passwords using a graphical user interface.  
![Screenshot from 2025-01-23 18-19-57](https://github.com/user-attachments/assets/95ed9405-9239-4b38-bdb0-e2d7f91145df)

See the [upgrade map](ROADMAP.md) for the baseline review and planned checks.

## Features  
- Uses Python's `secrets` module to generate passwords from the chosen groups. Every picked group appears in the result. Use 1 to 100 characters and allow at least one slot per group.
- Interactive GUI built using Tkinter.  
- Includes a "Copy to Clipboard" button for easy usage.  
- Implements best practices for password creation.  

## Technologies Used  
- Python  
- Tkinter (for GUI)  

## Usage  
1. Clone the repository:  
   ```bash  
   pip install tk
   git clone https://github.com/Ilia-Shakeri/password-generator.git  
   cd password-generator
   python password-generator.py
