# Imports standards.
import pathlib
import sys
import logging
import datetime
from logging.handlers import RotatingFileHandler

# Configure les niveaux de journalisation.
logging_level_dict = {
    'debug': 10,
    'info': 20,
    'warning': 30,
    'error': 40,
    'critical': 50
}
logging_level = logging_level_dict['info']

# Types d'affichage du journal.
logging_output = 'console' # 'console' or 'file' or 'dated_file'

# Taille maximale d'un journal en octets (pour 'file' et 'dated_file').
logging_size = 2000000

# Nombre de fichiers de journalisation à conserver (pour 'file' et 'dated_file').
logging_backup_file = 0

# Configure le logger en fonction du type d'affichage du journal.
if logging_output == 'console':
    logging.basicConfig(
        format='%(asctime)s %(levelname)s %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        encoding='utf-8',
        level=logging_level
    )
else:
    # Définit le chemin absolu du script actuel et du dossier parent.
    current_script_path = pathlib.Path(sys.argv[0]).resolve()
    directory = current_script_path.parent
    
    log_directory = directory / 'log'
    log_directory.mkdir(exist_ok=True)

    if logging_output == 'dated_file':
        log_file_name = datetime.datetime.now().strftime('log_%Y_%m_%d_%Hh%Mm%Ss.txt')
    else: # logging_output == 'file':
        log_file_name = 'log.txt'
    log_file = log_directory / log_file_name

    logging.basicConfig(
        handlers=[RotatingFileHandler(log_file, maxBytes=logging_size, backupCount=logging_backup_file)],
        format='%(asctime)s %(levelname)s %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        encoding='utf-8',
        level=logging_level
    )

if __name__ == '__main__':
    print(f'logging_level: {logging_level}')
    print(f'logging_output: {logging_output}')
    print(f'logging_size: {logging_size}')
    print(f'logging_backup_file: {logging_backup_file}')