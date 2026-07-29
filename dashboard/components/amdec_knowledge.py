# -*- coding: utf-8 -*-

"""
RE-EXPORT de la base de connaissance AMDEC.

Ce fichier importe tout depuis src/amdec_knowledge.py pour éviter la
duplication. La source unique de vérité est dans src/amdec_knowledge.py.
"""

import sys
import os

# Ajouter le dossier src/ au chemin d'import
_src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

try:
    from amdec_knowledge import (  # noqa: E402, F401
        AMDEC_TABLE,
        AMDEC_PAR_ID,
        MAPPING_VARIABLE_AMDEC,
        MODES_NON_COUVERTS_PAR_CAPTEURS,
        meilleure_correspondance_amdec,
        niveau_urgence,
    )
except ImportError as exc:
    raise ImportError(
        f"Impossible de charger la base de connaissance AMDEC depuis {_src_dir}. "
        "Vérifie que le fichier src/amdec_knowledge.py existe toujours à cet emplacement."
    ) from exc
