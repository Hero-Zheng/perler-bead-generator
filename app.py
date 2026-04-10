from flask import Flask, render_template, request, jsonify, send_file
from PIL import Image
import numpy as np
import io
import base64
from collections import Counter

app = Flask(__name__)

# 常见拼豆品牌色号 (Perler/Hama/Nabbi 等常用色)
PERLER_COLORS = [
    {"name": "White", "hex": "#FFFFFF", "code": "01"},
    {"name": "Cream", "hex": "#FFFDD0", "code": "02"},
    {"name": "Yellow", "hex": "#FFF200", "code": "03"},
    {"name": "Orange", "hex": "#FFAA00", "code": "04"},
    {"name": "Red", "hex": "#FF0000", "code": "05"},
    {"name": "Purple", "hex": "#800080", "code": "06"},
    {"name": "Dark Blue", "hex": "#00008B", "code": "07"},
    {"name": "Light Blue", "hex": "#87CEEB", "code": "08"},
    {"name": "Dark Green", "hex": "#006400", "code": "09"},
    {"name": "Light Green", "hex": "#90EE90", "code": "10"},
    {"name": "Brown", "hex": "#8B4513", "code": "11"},
    {"name": "Tan", "hex": "#D2B48C", "code": "12"},
    {"name": "Light Brown", "hex": "#C4A484", "code": "13"},
    {"name": "Black", "hex": "#000000", "code": "14"},
    {"name": "Gray", "hex": "#808080", "code": "15"},
    {"name": "Light Gray", "hex": "#D3D3D3", "code": "16"},
    {"name": "Pink", "hex": "#FFC0CB", "code": "17"},
    {"name": "Hot Pink", "hex": "#FF69B4", "code": "18"},
    {"name": "Magenta", "hex": "#FF00FF", "code": "19"},
    {"name": "Cyan", "hex": "#00FFFF", "code": "20"},
    {"name": "Teal", "hex": "#008080", "code": "21"},
    {"name": "Lime", "hex": "#00FF00", "code": "22"},
    {"name": "Pastel Blue", "hex": "#AEC6CF", "code": "23"},
    {"name": "Pastel Green", "hex": "#77DD77", "code": "24"},
    {"name": "Pastel Yellow", "hex": "#FDFD96", "code": "25"},
    {"name": "Pastel Purple", "hex": "#B39EB5", "code": "26"},
    {"name": "Pastel Pink", "hex": "#FFB3BA", "code": "27"},
    {"name": "Peach", "hex": "#FFDAB9", "code": "28"},
    {"name": "Salmon", "hex": "#FA8072", "code": "29"},
    {"name": "Coral", "hex": "#FF7F50", "code": "30"},
    {"name": "Turquoise", "hex": "#40E0D0", "code": "31"},
    {"name": "Navy", "hex": "#000080", "code": "32"},
    {"name": "Royal Blue", "hex": "#4169E1", "code": "33"},
    {"name": "Sky Blue", "hex": "#87CEFA", "code": "34"},
    {"name": "Forest Green", "hex": "#228B22", "code": "35"},
    {"name": "Mint", "hex": "#98FF98", "code": "36"},
    {"name": "Olive", "hex": "#808000", "code": "37"},
    {"name": "Khaki", "hex": "#F0E68C", "code": "38"},
    {"name": "Gold", "hex": "#FFD700", "code": "39"},
    {"name": "Copper", "hex": "#B87333", "code": "40"},
    {"name": "Silver", "hex": "#C0C0C0", "code": "41"},
    {"name": "Charcoal", "hex": "#36454F", "code": "42"},
    {"name": "Burgundy", "hex": "#800020", "code": "43"},
    {"name": "Plum", "hex": "#8E4585", "code": "44"},
    {"name": "Lavender", "hex": "#E6E6FA", "code": "45"},
    {"name": "Beige", "hex": "#F5F5DC", "code": "46"},
    {"name": "Ivory", "hex": "#FFFFF0", "code": "47"},
    {"name": "Crimson", "hex": "#DC143C", "code": "48"},
]

def hex_to_rgb(hex_color):
    """Convert hex color to RGB tuple"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def color_distance(c1, c2):
    """Calculate Euclidean distance between two colors"""
    return sum((a - b) ** 2 for a, b in zip(c1, c2)) ** 0.5

def find_closest_color(pixel_color, color_palette):
    """Find the closest color in the palette"""
    min_distance = float('inf')
    closest_color = color_palette[0]
    
    for color in color_palette:
        palette_rgb = hex_to_rgb(color['hex'])
        dist = color_distance(pixel_color, palette_rgb)
        if dist < min_distance:
            min_distance = dist
            closest_color = color
    
    return closest_color

def reduce_colors(pixel_data, max_colors):
    """Reduce the number of colors used in the image"""
    if max_colors >= len(PERLER_COLORS):
        return PERLER_COLORS
    
    # Count color usage
    color_counts = Counter()
    for row in pixel_data:
        for pixel in row:
            color_counts[pixel['code']] += 1
    
    # Get most used colors up to max_colors
    most_used = color_counts.most_common(max_colors)
    used_codes = {code for code, _ in most_used}
    
    # Filter palette to only include used colors
    reduced_palette = [c for c in PERLER_COLORS if c['code'] in used_codes]
    
    # If we have fewer than max_colors, fill with unused colors from palette
    if len(reduced_palette) < max_colors:
        unused = [c for c in PERLER_COLORS if c['code'] not in used_codes]
        reduced_palette.extend(unused[:max_colors - len(reduced_palette)])
    
    return reduced_palette

def process_image(image, grid_size, max_colors):
    """Process image and convert to perler bead pattern"""
    # Resize image to grid size
    img = image.convert('RGB')
    img = img.resize((grid_size, grid_size), Image.Resampling.LANCZOS)
    
    # Convert to numpy array
    pixels = np.array(img)
    
    # Map each pixel to closest perler color
    pixel_data = []
    for y in range(grid_size):
        row = []
        for x in range(grid_size):
            rgb = tuple(pixels[y, x])
            closest = find_closest_color(rgb, PERLER_COLORS)
            row.append({
                'x': x,
                'y': y,
                'original_rgb': rgb,
                'color': closest
            })
        pixel_data.append(row)
    
    # Reduce colors if needed
    if max_colors < len(PERLER_COLORS):
        reduced_palette = reduce_colors(pixel_data, max_colors)
        
        # Remap pixels to reduced palette
        for y in range(grid_size):
            for x in range(grid_size):
                original_rgb = pixel_data[y][x]['original_rgb']
                closest = find_closest_color(original_rgb, reduced_palette)
                pixel_data[y][x]['color'] = closest
    
    # Generate bead count summary
    bead_counts = Counter()
    for row in pixel_data:
        for pixel in row:
            bead_counts[pixel['color']['code']] += 1
    
    bead_summary = []
    for code, count in sorted(bead_counts.items()):
        color_info = next(c for c in PERLER_COLORS if c['code'] == code)
        bead_summary.append({
            'code': code,
            'name': color_info['name'],
            'hex': color_info['hex'],
            'count': count
        })
    
    return pixel_data, bead_summary

def create_preview_image(pixel_data, grid_size):
    """Create a preview image from pixel data"""
    img = Image.new('RGB', (grid_size * 10, grid_size * 10))
    pixels = img.load()
    
    for y in range(grid_size):
        for x in range(grid_size):
            color = pixel_data[y][x]['color']
            rgb = hex_to_rgb(color['hex'])
            # Fill 10x10 block for each pixel
            for dy in range(10):
                for dx in range(10):
                    pixels[x * 10 + dx, y * 10 + dy] = rgb
    
    return img

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/colors', methods=['GET'])
def get_colors():
    """Get available perler colors"""
    return jsonify(PERLER_COLORS)

@app.route('/api/convert', methods=['POST'])
def convert_image():
    """Convert uploaded image to perler bead pattern"""
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        # Get parameters
        grid_size = int(request.form.get('grid_size', 50))
        max_colors = int(request.form.get('max_colors', 48))
        
        # Limit grid size
        grid_size = min(max(grid_size, 10), 100)
        max_colors = min(max(max_colors, 2), 48)
        
        # Load image
        image = Image.open(file.stream)
        
        # Process image
        pixel_data, bead_summary = process_image(image, grid_size, max_colors)
        
        # Create preview
        preview_img = create_preview_image(pixel_data, grid_size)
        
        # Convert preview to base64
        buffer = io.BytesIO()
        preview_img.save(buffer, format='PNG')
        preview_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        # Prepare response data (limit size for large grids)
        simplified_pixels = []
        for row in pixel_data:
            simplified_row = []
            for pixel in row:
                simplified_row.append({
                    'c': pixel['color']['code'],
                    'h': pixel['color']['hex']
                })
            simplified_pixels.append(simplified_row)
        
        return jsonify({
            'success': True,
            'grid_size': grid_size,
            'pixel_data': simplified_pixels,
            'bead_summary': bead_summary,
            'preview': f'data:image/png;base64,{preview_base64}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/download-pattern', methods=['POST'])
def download_pattern():
    """Download pattern as text file"""
    data = request.json
    grid_size = data.get('grid_size', 50)
    pixel_data = data.get('pixel_data', [])
    bead_summary = data.get('bead_summary', [])
    
    # Create pattern text
    lines = []
    lines.append("=" * 50)
    lines.append("PERLER BEAD PATTERN")
    lines.append("=" * 50)
    lines.append(f"Grid Size: {grid_size}x{grid_size}")
    lines.append("")
    
    # Color legend
    lines.append("COLOR LEGEND:")
    lines.append("-" * 30)
    for bead in bead_summary:
        lines.append(f"[{bead['code']}] {bead['name']} - {bead['count']} beads")
    lines.append("")
    
    # Pattern grid
    lines.append("PATTERN GRID:")
    lines.append("-" * 30)
    for row in pixel_data:
        line = ''.join(p['c'] for p in row)
        lines.append(line)
    lines.append("")
    
    lines.append("=" * 50)
    lines.append("Generated by Perler Bead App")
    lines.append("=" * 50)
    
    # Create response
    output = '\n'.join(lines)
    buffer = io.BytesIO(output.encode('utf-8'))
    buffer.seek(0)
    
    return send_file(
        buffer,
        mimetype='text/plain',
        as_attachment=True,
        download_name='perler_pattern.txt'
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)