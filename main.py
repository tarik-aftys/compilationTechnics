"""Main entry point for EBNF to Railroad Diagram converter."""
import argparse
import os
import sys
import webbrowser
import tkinter as tk
from tkinter import scrolledtext, messagebox, filedialog
from pathlib import Path
from ebnf_parser import parse_ebnf
from core import simplify_grammar, grammar_to_js
from html_generator import generate_html


def main():
    """Main function."""
    # Check if command line arguments are provided
    if len(sys.argv) > 1:
        # Use command line mode
        parser = argparse.ArgumentParser(
            description="Generate Railroad diagrams from a EBNF grammar."
        )
        
        parser.add_argument(
            "-i", "--input",
            required=True,
            metavar="TARGET",
            help="EBNF grammar file location"
        )
        
        parser.add_argument(
            "-o", "--output",
            default=".",
            metavar="DIR",
            help="Output directory (default: current directory)"
        )
        
        parser.add_argument(
            "-w", "--watch",
            action="store_true",
            help="Watch changes to any EBNF in the current directory"
        )
        
        args = parser.parse_args()
        
        if args.watch:
            watch_mode()
        else:
            convert_file(args.input, args.output)
    else:
        # Open GUI mode
        open_gui()


def convert_file(input_path: str, output_dir: str):
    """Convert a single EBNF file to HTML."""
    input_path = os.path.abspath(input_path)
    output_dir = os.path.abspath(output_dir)
    
    if not os.path.exists(input_path):
        print(f"Error: Input file '{input_path}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    # Get base filename without extension
    file_name = Path(input_path).stem
    
    # Read EBNF file
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            ebnf_text = f.read()
    except Exception as e:
        print(f"Error reading file '{input_path}': {e}", file=sys.stderr)
        sys.exit(1)
    
    # Parse EBNF
    try:
        grammar = parse_ebnf(ebnf_text)
    except Exception as e:
        print(f"Error parsing EBNF: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Simplify grammar
    grammar = simplify_grammar(grammar)
    
    # Convert to JavaScript
    rules_js = grammar_to_js(grammar)
    
    # Generate HTML
    html_content = generate_html(file_name, rules_js)
    
    # Create output directory if needed
    os.makedirs(output_dir, exist_ok=True)
    
    # Write output file
    output_path = os.path.join(output_dir, f"{file_name}.html")
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f"Writing Railroad diagrams: {output_path}")
    except Exception as e:
        print(f"Error writing output file '{output_path}': {e}", file=sys.stderr)
        sys.exit(1)


def watch_mode():
    """Watch for changes to EBNF files in the current directory."""
    try:
        from watchdog.observers import Observer
        from watchdog.events import FileSystemEventHandler
    except ImportError:
        print("Error: 'watchdog' package is required for watch mode.", file=sys.stderr)
        print("Install it with: pip install watchdog", file=sys.stderr)
        sys.exit(1)
    
    class EBNFHandler(FileSystemEventHandler):
        def on_modified(self, event):
            if not event.is_directory and event.src_path.endswith('.ebnf'):
                print(f"Detected change in {event.src_path}")
                convert_file(event.src_path, ".")
    
    event_handler = EBNFHandler()
    observer = Observer()
    observer.schedule(event_handler, ".", recursive=False)
    observer.start()
    
    print("Watching for changes to .ebnf files in current directory...")
    print("Press Ctrl+C to stop.")
    
    try:
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


def open_gui():
    """Open the graphical user interface."""
    root = tk.Tk()
    root.title("EBNF to Railroad Diagram Converter")
    root.geometry("900x700")
    
    # Main frame
    main_frame = tk.Frame(root, padx=10, pady=10)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    # Title label
    title_label = tk.Label(
        main_frame, 
        text="Entrez votre grammaire EBNF:", 
        font=("Arial", 12, "bold")
    )
    title_label.pack(anchor=tk.W, pady=(0, 5))
    
    # Text area for EBNF input
    text_area = scrolledtext.ScrolledText(
        main_frame,
        wrap=tk.WORD,
        width=80,
        height=25,
        font=("Consolas", 10)
    )
    text_area.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
    
    # Example EBNF grammar
    example_grammar = """expression = term, { ('+' | '-'), term } ;
term = factor, { ('*' | '/'), factor } ;
factor = number | '(' , expression , ')' ;
number = digit, { digit } ;
digit = '0' | '1' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' ;"""
    
    text_area.insert("1.0", example_grammar)
    
    # Status label
    status_label = tk.Label(
        main_frame,
        text="Prêt",
        fg="green",
        font=("Arial", 9)
    )
    status_label.pack(anchor=tk.W, pady=(0, 5))
    
    # Button frame
    button_frame = tk.Frame(main_frame)
    button_frame.pack(fill=tk.X, pady=(0, 5))
    
    def generate_diagram():
        """Generate the HTML diagram from the EBNF text."""
        ebnf_text = text_area.get("1.0", tk.END).strip()
        
        if not ebnf_text:
            messagebox.showerror("Erreur", "Veuillez entrer une grammaire EBNF.")
            status_label.config(text="Erreur: Grammaire vide", fg="red")
            return
        
        try:
            # Parse EBNF
            grammar = parse_ebnf(ebnf_text)
            
            # Simplify grammar
            grammar = simplify_grammar(grammar)
            
            # Convert to JavaScript
            rules_js = grammar_to_js(grammar)
            
            # Generate HTML
            html_content = generate_html("grammar", rules_js)
            
            # Ask for output file location
            output_path = filedialog.asksaveasfilename(
                defaultextension=".html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
                title="Enregistrer le diagramme"
            )
            
            if output_path:
                # Write output file
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                
                status_label.config(
                    text=f"Succès! Fichier enregistré: {output_path}",
                    fg="green"
                )
                
                # Ask if user wants to open the file
                if messagebox.askyesno("Succès", "Diagramme généré avec succès!\nVoulez-vous ouvrir le fichier?"):
                    webbrowser.open(f"file://{os.path.abspath(output_path)}")
            else:
                status_label.config(text="Annulé", fg="orange")
                
        except Exception as e:
            error_msg = str(e)
            messagebox.showerror("Erreur de parsing", f"Erreur lors du parsing EBNF:\n{error_msg}")
            status_label.config(text=f"Erreur: {error_msg}", fg="red")
    
    def clear_text():
        """Clear the text area."""
        text_area.delete("1.0", tk.END)
        status_label.config(text="Zone de texte effacée", fg="blue")
    
    def load_file():
        """Load EBNF from a file."""
        file_path = filedialog.askopenfilename(
            filetypes=[("EBNF files", "*.ebnf"), ("Text files", "*.txt"), ("All files", "*.*")],
            title="Charger un fichier EBNF"
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                text_area.delete("1.0", tk.END)
                text_area.insert("1.0", content)
                status_label.config(text=f"Fichier chargé: {os.path.basename(file_path)}", fg="green")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors du chargement du fichier:\n{e}")
                status_label.config(text=f"Erreur: {str(e)}", fg="red")
    
    # Buttons
    generate_btn = tk.Button(
        button_frame,
        text="Générer le diagramme",
        command=generate_diagram,
        bg="#4CAF50",
        fg="white",
        font=("Arial", 10, "bold"),
        padx=20,
        pady=5
    )
    generate_btn.pack(side=tk.LEFT, padx=(0, 5))
    
    load_btn = tk.Button(
        button_frame,
        text="Charger un fichier",
        command=load_file,
        bg="#2196F3",
        fg="white",
        font=("Arial", 10),
        padx=20,
        pady=5
    )
    load_btn.pack(side=tk.LEFT, padx=(0, 5))
    
    clear_btn = tk.Button(
        button_frame,
        text="Effacer",
        command=clear_text,
        bg="#f44336",
        fg="white",
        font=("Arial", 10),
        padx=20,
        pady=5
    )
    clear_btn.pack(side=tk.LEFT)
    
    # Run the GUI
    root.mainloop()


if __name__ == "__main__":
    main()

