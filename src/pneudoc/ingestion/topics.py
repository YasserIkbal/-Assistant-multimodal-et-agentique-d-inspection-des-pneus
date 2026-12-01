"""Banque de sujets techniques SYNTHÉTIQUES (valeurs fictives de démonstration).

Famille A = pneus tourisme / utilitaires légers ; famille B = pneus poids lourds / agricoles ;
"AB" = contenu commun aux deux familles. Les valeurs de politique de flotte (âge, sculpture)
sont fictives : elles servent uniquement à la démonstration et à l'évaluation.
"""
from __future__ import annotations

NOUNS = {
    "A": ["pneu tourisme", "pneu de voiture", "pneu de véhicule utilitaire léger"],
    "B": ["pneu poids lourd", "pneu de camion", "pneu agricole"],
}
FAMILY_LABEL = {"A": "pneu tourisme ou utilitaire léger", "B": "pneu poids lourd ou agricole"}
Q_PREFIXES = ["", "Dans le guide de la flotte, "]
AB_PREFIXES = ["", "Dans la flotte, ", "Pour l'inspection, ", "Concrètement, "]

# id -> {title, A/B/AB: texte, q: gabarits de questions ({n} = nom du pneu), kw: mots-clés de réponse}
TOPICS: dict[str, dict] = {
    "dot_code": {
        "title": "Lecture du code DOT",
        "AB": "Le code DOT est gravé sur l'un des flancs du pneu. Ses quatre derniers chiffres donnent la date de fabrication : les deux premiers indiquent la semaine, les deux suivants l'année. Exemple : 2319 correspond à la 23e semaine de 2019.",
        "q": [
            "Comment lire le code DOT d'un pneu ?",
            "Que signifient les quatre derniers chiffres du code DOT ?",
            "Comment connaître la date de fabrication d'un pneu ?",
            "Que veut dire 2319 dans un code DOT ?",
        ],
        "kw": {"AB": ["semaine", "année"]},
    },
    "dot_unreadable": {
        "title": "Code DOT illisible ou partiel",
        "AB": "Si le code DOT est illisible ou partiel, demander une photographie rapprochée après nettoyage du flanc. À défaut, l'âge est classé « inconnu » et aucune conclusion sur l'âge n'est tirée.",
        "q": [
            "Que faire si le code DOT est illisible ?",
            "Comment traiter un code DOT partiel sur la photo ?",
            "Peut-on conclure sur l'âge quand le DOT est effacé ?",
            "Que faire quand la date de fabrication n'est pas lisible ?",
        ],
        "kw": {"AB": ["photographie rapprochée", "inconnu"]},
    },
    "age_policy": {
        "title": "Âge maximal des pneus (politique de flotte)",
        "A": "Politique de flotte (valeurs fictives de démonstration) pour le {label}. Âge de revue : 6 ans. Âge de remplacement : 10 ans. L'âge est calculé à partir de la date de fabrication lue sur le code DOT, quel que soit le niveau d'usure.",
        "B": "Politique de flotte (valeurs fictives de démonstration) pour le {label}. Âge de revue : 5 ans. Âge de remplacement : 8 ans. L'âge est calculé à partir de la date de fabrication lue sur le code DOT, quel que soit le niveau d'usure.",
        "q": [
            "À partir de quel âge faut-il remplacer un {n} ?",
            "Quel est l'âge limite d'un {n} dans la flotte ?",
            "Au bout de combien d'années un {n} doit-il être revu ?",
            "Quel âge de remplacement s'applique à un {n} ?",
        ],
        "kw": {"A": ["10 ans"], "B": ["8 ans"]},
    },
    "size_marking": {
        "title": "Lecture des dimensions gravées",
        "A": "Lecture d'un marquage de {label}, par exemple 205/55 R16 91V : 205 mm de largeur de bande, rapport hauteur/largeur de 55 %, construction radiale (R), jante de 16 pouces, indice de charge 91 et symbole de vitesse V.",
        "B": "Lecture d'un marquage de {label}, par exemple 315/80 R22.5 156/150L : 315 mm de largeur, rapport hauteur/largeur de 80 %, construction radiale (R), jante de 22,5 pouces, indices de charge 156 (montage simple) et 150 (montage jumelé), symbole de vitesse L.",
        "q": [
            "Que signifient les chiffres du marquage d'un {n} ?",
            "Comment interpréter la dimension gravée sur le flanc d'un {n} ?",
            "Que veut dire la lettre R dans le marquage d'un {n} ?",
            "Comment lire la largeur et le rapport dans le marquage d'un {n} ?",
        ],
        "kw": {"A": ["16 pouces"], "B": ["22,5 pouces"]},
    },
    "load_index": {
        "title": "Indice de charge",
        "A": "L'indice de charge d'un {label} est un code unique (par exemple 91, soit 615 kg par pneu). Il ne doit jamais être inférieur à celui du certificat d'immatriculation du véhicule.",
        "B": "L'indice de charge d'un {label} comporte deux valeurs : la première pour le montage simple, la seconde pour le montage jumelé (par exemple 156/150). Le montage jumelé impose la valeur la plus basse.",
        "q": [
            "Qu'est-ce que l'indice de charge d'un {n} ?",
            "Comment lire l'indice de charge d'un {n} ?",
            "Quel indice de charge faut-il respecter sur un {n} ?",
            "Pourquoi l'indice de charge est-il important pour un {n} ?",
        ],
        "kw": {"A": ["615 kg"], "B": ["jumelé"]},
    },
    "speed_symbol": {
        "title": "Symbole de vitesse",
        "A": "Le symbole de vitesse d'un {label} est une lettre (par exemple V pour 240 km/h). Il ne doit pas être inférieur à celui prescrit pour le véhicule.",
        "B": "Pour un {label}, le symbole de vitesse est généralement L (120 km/h) ou M (130 km/h) ; il limite la vitesse maximale du véhicule chargé.",
        "q": [
            "Que signifie le symbole de vitesse d'un {n} ?",
            "Quelle vitesse correspond à la lettre sur le flanc d'un {n} ?",
            "Le symbole de vitesse d'un {n} a-t-il une importance ?",
            "Comment lire le symbole de vitesse sur un {n} ?",
        ],
        "kw": {"A": ["240 km/h"], "B": ["120 km/h"]},
    },
    "wear_indicator": {
        "title": "Témoins d'usure (TWI)",
        "A": "Les témoins d'usure (TWI) du {label} sont de petits ressauts de 1,6 mm situés au fond des rainures principales. Lorsque la bande de roulement affleure les témoins, le pneu a atteint sa limite d'usure.",
        "B": "Sur un {label}, les témoins d'usure sont repérés par un petit triangle ou le sigle TWI sur le flanc et situés dans les rainures principales. Leur hauteur est de 2 mm : au niveau des témoins, le pneu doit être remplacé.",
        "q": [
            "Où se trouvent les témoins d'usure d'un {n} ?",
            "Que sont les témoins d'usure (TWI) d'un {n} ?",
            "Comment repérer la limite d'usure d'un {n} ?",
            "À quoi servent les indicateurs d'usure d'un {n} ?",
        ],
        "kw": {"A": ["1,6 mm"], "B": ["2 mm"]},
    },
    "tread_threshold": {
        "title": "Seuils de profondeur de sculpture",
        "A": "Seuils internes de profondeur de sculpture (valeurs fictives de démonstration) pour le {label} : alerte à 3 mm, remplacement à 1,6 mm. Une photographie ne permet pas de mesurer la profondeur : demander une mesure à la jauge.",
        "B": "Seuils internes de profondeur de sculpture (valeurs fictives de démonstration) pour le {label} : alerte à 4 mm, remplacement à 2 mm. Une photographie ne permet pas de mesurer la profondeur : demander une mesure à la jauge.",
        "q": [
            "Quelle profondeur de sculpture impose le remplacement d'un {n} ?",
            "À quelle profondeur déclenche-t-on l'alerte pour un {n} ?",
            "Peut-on mesurer la profondeur de sculpture d'un {n} sur photo ?",
            "Quels sont les seuils de sculpture pour un {n} ?",
        ],
        "kw": {"A": ["1,6 mm", "3 mm"], "B": ["2 mm", "4 mm"]},
    },
    "wear_center": {
        "title": "Usure au centre de la bande",
        "A": "Une usure marquée au centre de la bande de roulement d'un {label} indique en général un surgonflage. Vérifier la pression à froid et la corriger selon la plaque du véhicule.",
        "B": "Une usure marquée au centre de la bande de roulement d'un {label} indique en général un surgonflage ou une charge insuffisante sur l'essieu. Vérifier la pression à froid et la répartition de la charge.",
        "q": [
            "Que signifie une usure au centre de la bande de roulement d'un {n} ?",
            "Pourquoi un {n} s'use-t-il au centre ?",
            "Quelle est la cause d'une usure centrale sur un {n} ?",
            "Comment interpréter une bande usée au milieu sur un {n} ?",
        ],
        "kw": {"A": ["surgonflage"], "B": ["surgonflage", "charge"]},
    },
    "wear_edges": {
        "title": "Usure sur les deux épaules",
        "A": "Une usure sur les deux épaules d'un {label} indique en général un sous-gonflage prolongé. Contrôler la pression à froid et rechercher une fuite lente.",
        "B": "Une usure sur les deux épaules d'un {label} indique en général un sous-gonflage ou une surcharge prolongée. Contrôler la pression à froid et la charge transportée.",
        "q": [
            "Que signifie une usure sur les deux épaules d'un {n} ?",
            "Pourquoi les bords d'un {n} s'usent-ils plus vite ?",
            "Quelle est la cause d'une usure des épaules sur un {n} ?",
            "Comment interpréter des épaules usées sur un {n} ?",
        ],
        "kw": {"A": ["sous-gonflage"], "B": ["surcharge"]},
    },
    "wear_one_side": {
        "title": "Usure d'un seul côté",
        "A": "Une usure sur un seul côté d'un {label} révèle un défaut de géométrie (parallélisme ou carrossage). Demander un contrôle de géométrie avant de monter un pneu neuf.",
        "B": "Une usure sur un seul côté d'un {label}, surtout sur l'essieu directeur, révèle un défaut de parallélisme ou une articulation usée. Demander un contrôle de l'essieu avant de monter un pneu neuf.",
        "q": [
            "Que signifie une usure d'un seul côté sur un {n} ?",
            "Pourquoi un {n} s'use-t-il d'un côté seulement ?",
            "Quelle est la cause d'une usure unilatérale d'un {n} ?",
            "Comment interpréter une usure asymétrique sur un {n} ?",
        ],
        "kw": {"A": ["géométrie"], "B": ["essieu"]},
    },
    "cracks": {
        "title": "Fissures et craquelures du flanc",
        "A": "De fines craquelures sur le flanc d'un {label} traduisent un vieillissement du caoutchouc : les noter et surveiller. Des fissures profondes ou laissant voir la toile imposent le retrait immédiat.",
        "B": "De fines craquelures sur le flanc d'un {label} traduisent un vieillissement ou des échauffements répétés : les noter et surveiller. Des fissures profondes ou laissant voir la toile imposent le retrait immédiat.",
        "q": [
            "Que faire face à des fissures sur le flanc d'un {n} ?",
            "Quelle gravité pour des craquelures sur un {n} ?",
            "Quand retirer un {n} fissuré ?",
            "Comment distinguer craquelures et fissures profondes sur un {n} ?",
        ],
        "kw": {"A": ["vieillissement"], "B": ["échauffements"]},
    },
    "bulge": {
        "title": "Hernie ou bosse sur le flanc",
        "A": "Une hernie ou une bosse sur le flanc d'un {label} signale une rupture de la carcasse : retrait immédiat du service, signalement au responsable, aucune réparation admise.",
        "B": "Une hernie ou une bosse sur le flanc d'un {label} signale une rupture de la carcasse : retrait immédiat du service, signalement au responsable de parc, aucune réparation admise.",
        "q": [
            "Que signifie une bosse sur le flanc d'un {n} ?",
            "Que faire d'un {n} qui présente une hernie ?",
            "Un {n} avec une hernie peut-il être réparé ?",
            "Quelle est la gravité d'une hernie sur un {n} ?",
        ],
        "kw": {"A": ["rupture de la carcasse"], "B": ["rupture de la carcasse"]},
    },
    "foreign_object": {
        "title": "Corps étranger dans la bande",
        "A": "Un corps étranger planté dans la bande de roulement d'un {label} ne doit pas être retiré sur place : le photographier, le signaler et faire contrôler le pneu par un atelier.",
        "B": "Un corps étranger planté dans la bande de roulement d'un {label} ne doit pas être retiré sur place : le photographier, le signaler au responsable de parc et faire contrôler le pneu par un atelier agréé.",
        "q": [
            "Que faire d'un clou planté dans un {n} ?",
            "Peut-on retirer un corps étranger d'un {n} sur place ?",
            "Comment traiter une perforation sur un {n} ?",
            "Quelle procédure pour un objet coincé dans la bande d'un {n} ?",
        ],
        "kw": {"A": ["atelier"], "B": ["atelier agréé"]},
    },
    "emergency_removal": {
        "title": "Motifs de retrait immédiat",
        "AB": "Sont des motifs de retrait immédiat du service : hernie, fissure profonde, cordes ou toile apparentes, coupure atteignant la carcasse, perforation de la bande de roulement.",
        "q": [
            "Quels sont les motifs de retrait immédiat d'un pneu ?",
            "Quand faut-il retirer un pneu immédiatement du service ?",
            "Quels défauts imposent un retrait immédiat ?",
            "Quels dommages interdisent de continuer à rouler avec un pneu ?",
        ],
        "kw": {"AB": ["hernie", "fissure profonde"]},
    },
    "pressure_check": {
        "title": "Contrôle de la pression",
        "A": "Contrôle de la pression à froid du {label} tous les 15 jours, selon les valeurs de la plaque du véhicule.",
        "B": "Contrôle de la pression à froid du {label} chaque semaine et avant tout long trajet, selon le plan de charge du véhicule.",
        "q": [
            "À quelle fréquence contrôler la pression d'un {n} ?",
            "Quand vérifier la pression du {n} ?",
            "Comment organiser le contrôle de pression d'un {n} ?",
            "Quelle périodicité pour la pression d'un {n} ?",
        ],
        "kw": {"A": ["15 jours"], "B": ["chaque semaine"]},
    },
    "photo_protocol": {
        "title": "Protocole de prise de photo",
        "AB": "Pour une photographie exploitable : lumière diffuse, flanc entier dans le cadre, code DOT photographié de près, marquage lisible. Nettoyer le flanc au besoin avant la prise de vue.",
        "q": [
            "Comment photographier un pneu pour l'analyse ?",
            "Quelles conditions pour une bonne photo de flanc ?",
            "Comment prendre en photo le code DOT ?",
            "Quels conseils pour une photo de pneu exploitable ?",
        ],
        "kw": {"AB": ["lumière diffuse", "de près"]},
    },
    "ticket_procedure": {
        "title": "Contenu d'un ticket de remplacement",
        "AB": "Un ticket de remplacement comporte l'identifiant de l'équipement (véhicule et position), le motif, les observations et les références documentaires. Il n'est créé qu'après approbation explicite de l'utilisateur.",
        "q": [
            "Que contient un ticket de remplacement de pneu ?",
            "Comment est créé un ticket de remplacement ?",
            "Qui approuve la création d'un ticket de remplacement ?",
            "Quelles informations figurent dans un ticket de pneu ?",
        ],
        "kw": {"AB": ["approbation explicite"]},
    },
    "position_codes": {
        "title": "Codes de position",
        "AB": "Positions : AVG avant gauche, AVD avant droit, ARG arrière gauche, ARD arrière droit. Pour les poids lourds, la position est précédée de l'essieu (E2G, E3D). L'identifiant d'équipement s'écrit véhicule-position, par exemple VH12-AVG.",
        "q": [
            "Que signifient AVG, AVD, ARG et ARD ?",
            "Comment s'écrit l'identifiant d'un pneu dans la flotte ?",
            "Comment repérer la position d'un pneu sur un poids lourd ?",
            "Que veut dire VH12-AVG ?",
        ],
        "kw": {"AB": ["avant gauche"]},
    },
    "rotation": {
        "title": "Permutation des pneus",
        "A": "Permutation des pneus ({label}) tous les 10 000 km selon le plan du constructeur.",
        "B": "Pour un {label}, permutation selon le plan d'essieux, en principe tous les 30 000 km.",
        "q": [
            "Tous les combien de kilomètres permuter un {n} ?",
            "Quelle périodicité de permutation pour un {n} ?",
            "Faut-il permuter les pneus d'un {n} ?",
            "Quel plan de permutation pour un {n} ?",
        ],
        "kw": {"A": ["10 000 km"], "B": ["30 000 km"]},
    },
    "mixing": {
        "title": "Mélange de pneus sur un essieu",
        "A": "Ne pas monter sur un même essieu des pneus ({label}) de dimensions, de structure ou de profondeur d'usure très différentes.",
        "B": "Ne pas monter en jumelage ou sur un même essieu des pneus ({label}) de dimensions, de structure ou de profondeur d'usure très différentes.",
        "q": [
            "Peut-on mélanger des types de {n} sur un même essieu ?",
            "Peut-on monter deux {n} différents sur le même essieu ?",
            "Que dit la règle sur le mélange de {n} ?",
            "Les dimensions de {n} doivent-elles être identiques sur un essieu ?",
        ],
        "kw": {"A": ["même essieu"], "B": ["jumelage"]},
    },
    "storage": {
        "title": "Stockage des pneus de rechange",
        "A": "Stockage des pneus de rechange ({label}) : à l'abri de la lumière, de la chaleur et de l'ozone, couchés en piles de quatre au maximum.",
        "B": "Stockage des pneus de rechange ({label}) : à l'abri de la lumière, de la chaleur et de l'ozone, debout sur palette.",
        "q": [
            "Comment stocker un {n} de rechange ?",
            "Où ranger les {n} en réserve ?",
            "Quelles conditions de stockage pour un {n} ?",
            "Faut-il empiler les {n} de rechange ?",
        ],
        "kw": {"A": ["piles de quatre"], "B": ["palette"]},
    },
    "retread": {
        "title": "Rechapage",
        "A": "Les pneus tourisme ne sont pas rechapés dans la flotte : un {label} atteint sa fin de vie au seuil de remplacement.",
        "B": "Un {label} peut être rechapé si la carcasse est saine et âgée de moins de 5 ans ; la décision revient à l'atelier agréé.",
        "q": [
            "Un {n} peut-il être rechapé ?",
            "Peut-on rechaper un {n} usé ?",
            "Quelles conditions pour rechaper un {n} ?",
            "Le rechapage d'un {n} est-il autorisé ?",
        ],
        "kw": {"A": ["pas rechapés"], "B": ["5 ans"]},
    },
    "season_marking": {
        "title": "Marquage 3PMSF",
        "A": "Le marquage 3PMSF (flocon de neige dans une montagne) identifie un {label} homologué pour la neige ; le marquage M+S seul n'est pas suffisant.",
        "q": [
            "Que signifie 3PMSF sur un {n} ?",
            "Que veut dire le flocon dans une montagne sur un {n} ?",
            "Le marquage M+S suffit-il pour un {n} en hiver ?",
        ],
        "kw": {"A": ["neige"]},
    },
    "agri_marking": {
        "title": "Marquage agricole R-1 / R-4",
        "B": "Sur un pneu agricole ({label}), le marquage R-1 correspond à une sculpture à crampons pour usage général, R-4 à une sculpture industrielle plus basse.",
        "q": [
            "Que signifie R-1 sur un {n} ?",
            "Quelle différence entre R-1 et R-4 sur un {n} ?",
            "Comment lire le marquage de sculpture d'un {n} ?",
        ],
        "kw": {"B": ["crampons"]},
    },
}

# Figures : type -> (titre, sujets illustrés, questions « schéma »)
FIGURE_KINDS = {
    "sidewall": {
        "caption": "Repérage des marquages du flanc : dimensions, indices et code DOT",
        "legend": "Le code DOT est gravé près de la jante ; les dimensions et les indices figurent au milieu du flanc.",
        "topics": ["dot_code", "size_marking", "load_index", "speed_symbol", "dot_unreadable"],
        "q": [
            "Montre où se trouve le code DOT sur le flanc",
            "Montre le schéma des marquages du flanc d'un pneu",
            "Montre où repérer les indices de charge et de vitesse sur le flanc",
        ],
    },
    "wear": {
        "caption": "Schéma des types d'usure : centre, deux épaules, un seul côté",
        "legend": "Trois profils de bande de roulement illustrent les usures centrale, des épaules et unilatérale.",
        "topics": ["wear_center", "wear_edges", "wear_one_side", "wear_indicator", "tread_threshold"],
        "q": [
            "Montre un schéma des usures irrégulières d'un pneu",
            "À quoi ressemblent l'usure centrale et l'usure des épaules ?",
            "Quel schéma illustre les types d'usure de bande de roulement ?",
        ],
    },
    "damage": {
        "caption": "Dommages du flanc : craquelures, fissure profonde, hernie",
        "legend": "Le schéma compare des craquelures superficielles, une fissure profonde et une hernie sur le flanc.",
        "topics": ["cracks", "bulge", "foreign_object", "emergency_removal"],
        "q": [
            "Montre un schéma d'une hernie et de fissures sur un flanc",
            "À quoi ressemble une fissure profonde sur un pneu ?",
            "Quel schéma illustre les dommages du flanc ?",
        ],
    },
    "positions": {
        "caption": "Codes de position des pneus : AVG, AVD, ARG, ARD",
        "legend": "Vue de dessus d'un véhicule avec les positions avant gauche, avant droite, arrière gauche et arrière droite.",
        "topics": ["position_codes"],
        "q": [
            "Montre le schéma des positions AVG AVD ARG ARD",
            "Montre où sont les positions de pneus sur le véhicule",
            "Quel schéma présente les codes de position ?",
        ],
    },
}

# Faits attendus dans les réponses (utilisés par l'évaluation)
def topic_families(topic_id: str) -> list[str]:
    t = TOPICS[topic_id]
    if "AB" in t:
        return ["AB"]
    return [f for f in ("A", "B") if f in t]


def topic_text(topic_id: str, family: str) -> str:
    t = TOPICS[topic_id]
    raw = t["AB"] if "AB" in t else t[family]
    fam = family if family in FAMILY_LABEL else "A"
    return raw.format(label=FAMILY_LABEL[fam])
