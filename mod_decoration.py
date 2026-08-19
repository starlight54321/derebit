from mod_logging import logging
from mod_message import message
from tkinter import messagebox
import time
import requests

decoration_wait_retry = 7
decoration_max_retry = 3

def decoration_function(function):
    """ 
    Décorateur pour gérer les exceptions liées à l'authentification.

    Args:
        function (callable): La fonction à décorer.

    Raises:
        requests.exceptions.ConnectionError: Si une erreur de connexion se produit.
    """
    def wrapper(*args, **kwargs):
        try:
            function(*args, **kwargs)
        except requests.exceptions.ConnectionError:
            logging.error(get_message('connexion_issue', args[0].host, args[0].port))
            messagebox.showwarning('Fortianalyzer', get_message('connexion_issue', args[0].host, args[0].port))
        except Exception as e:
            logging.error(e)
            messagebox.showwarning('Fortianalyzer', e)
    return wrapper

def decoration_response(function):
    """ 
    Décorateur pour gérer les tentatives de réessai lors de l'appel d'une fonction.

    Args:
        function (callable): La fonction à décorer.

    Returns:
        Response: La réponse de la fonction décorée, ou None si échoue après plusieurs tentatives.
    """
    def wrapper(*args, **kwargs):
        response = None
        # Boucle pour gérer les tentatives de réessai.
        for attempt in range(decoration_max_retry):
            try:
                # Si ce n'est pas la première tentative, on attend et récupère un nouveau token.
                if attempt > 0:
                    time.sleep(decoration_wait_retry)
                # On exécute la fonction. Le décorateur va attraper toute erreur et reboucler.
                response = function(*args, **kwargs)
                # Sort de la boucle si l'appel réussit.
                break
            except requests.exceptions.ConnectionError:
                logging.error(get_message('connexion_issue', args[0].host, args[0].port))
                messagebox.showwarning('Flowmatrix', get_message('connexion_issue', args[0].host, args[0].port))
            except Exception as e:
                # Affiche l'erreur dans le journal.
                logging.error(e)
                messagebox.showwarning('Fortianalyzer', e)
                # Affiche l'erreur dans une fenêtre messagebox si toutes les tentatives ont échoué.
        return response
    return wrapper