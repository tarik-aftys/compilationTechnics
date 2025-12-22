"""HTML generator for railroad diagrams."""
from typing import List, Tuple


def generate_html(title: str, rules: List[Tuple[str, str]]) -> str:
    """Generate HTML file with railroad diagrams."""
    base_style = "body{background-color:#f4f2ef}h1{font-family:sans-serif;font-size:1em}"
    
    html_parts = [
        "<!DOCTYPE HTML>",
        "<html>",
        "<head>",
        f"<title>{title}</title>",
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<style>{base_style}</style>",
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/railroad-diagrams@1.0.0/railroad-diagrams.css">',
        '<script src="https://cdn.jsdelivr.net/npm/railroad-diagrams@1.0.0/railroad-diagrams.min.js"></script>',
        "</head>",
        "<body>"
    ]
    
    for name, js_code in rules:
        html_parts.append(f"<h1>{name}</h1>")
        html_parts.append("<div>")
        html_parts.append(f"<script>{js_code}</script>")
        html_parts.append("</div>")
    
    html_parts.append("</body>")
    html_parts.append("</html>")
    
    return "\n".join(html_parts)

