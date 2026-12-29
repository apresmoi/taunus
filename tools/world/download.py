"""Download the original CC0 sources into the current scratch directory."""
import json
import subprocess
from pathlib import Path

sky = 'kloofendal_48d_partly_cloudy_puresky'
materials = ['bark_bluegum', 'gravel_road', 'sparse_grass', 'rock_face_03', 'rough_wood', 'worn_cracked_plaster', 'cobblestone_floor_08']
plants = ['grass_medium_01', 'searsia_lucida', 'grass_medium_02', 'weed_plant_02', 'shrub_01']


def fetch(url, name):
    path = Path(name)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['curl', '-fsSL', '--retry', '3', url, '-o', name + '.part'], check=True)
        Path(name + '.part').rename(path)
    return path


if __name__ == '__main__':
    for category in ['textures', 'models', 'hdris']:
        fetch('https://api.polyhaven.com/assets?t=' + category, 'ph-' + category + '.json')
    for name in plants + materials + [sky]:
        files = json.loads(fetch('https://api.polyhaven.com/files/' + name, name + '.json').read_text())
        if name in plants:
            model = files['gltf']['1k']['gltf']
            fetch(model['url'], name + '.gltf')
            for path, data in model['include'].items():
                fetch(data['url'], path)
        elif name in materials:
            if name == 'rock_face_03':
                fetch(files['nor_gl']['1k']['jpg']['url'], 'rock_normal.jpg')
            fetch(files['Diffuse']['1k']['jpg']['url'], name + '.jpg')
        else:
            fetch(files['hdri']['4k']['hdr']['url'], name + ".hdr")
