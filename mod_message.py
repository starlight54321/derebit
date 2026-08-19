# Imports standards.
import pathlib
import sys
import json
import yaml

def get_message(key, *args):
    """
    Retourne un message formaté à partir du dictionnaire de messages.
    
    Args:
        key (str): Une clé du dictionnaire de messages pour récupérer le message.
        *args: Les arguments à insérer dans le message.
    
    Returns:
        str: Le message correspondant à la clé avec les arguments insérés.
    """
    return message.get(key, 'Message not found').format(*args)

# Vérifie si on est dans un exécutable compilé et définit le chemin du script en cours d'exécution.
if getattr(sys, 'frozen', False):
    # Récupère le répertoire temporaire où PyInstaller extrait les fichiers
    current_script_path = pathlib.Path(sys._MEIPASS)
else:
    # Utilise le chemin du script source pendant le développement
    current_script_path = pathlib.Path(__file__).resolve().parent

# Définit le chemin complet du fichier YAML
template_file = current_script_path / 'message.yaml'

# Charge les messages personnalisés à partir du fichier YAML si celui-ci existe.
if template_file.exists():
    try:
        with open(template_file, encoding='utf-8') as f:
            message = yaml.safe_load(f)
    except Exception:
        message = {}
else:
    message = {}

if __name__ == '__main__':
    print(f'template_file: {template_file}')
    print(json.dumps(message, indent=4, ensure_ascii=False))