"""How well Berlin's young street-tree species stand drought, as graded in published lists.

Grades: 1 very suitable for dry sites, 2 suitable, 3 suitable with limits, 4 hardly suitable.

KLAM     Roloff, Bonn and Gillner (2008), "Klimawandel und Baumartenwahl in der Stadt:
         Entscheidungsfindung mit der Klima-Arten-Matrix", table 2, version 05-2008. The published
         extract lists only species graded 1 or 2 for drought that grow taller than 10 m.
         https://www.kaiserslautern.de/mb/themen/pbw/bebauungsplaene/innenstadt/koenigstr-a-s-s-pfaffstr/07c_klima-arten-matrix.pdf
CITY     Stadt Pforzheim (06/2021), tree list for development plans, column "Trockentoleranz",
         compiled from KLAM and the list of the German city garden offices (GALK): +++ is 1,
         ++ is 2, + is 3, - is 4 (the list explains every sign but the minus, read here as hardly
         suitable). Used only for species KLAM does not list.
         https://www.pforzheim.de/fileadmin/user_upload/bauen/bpl/bpl_rechtskraeftig/789/sb_vbp_kws10_heimanhachel_anhang_gehoelzauswahl-liste.pdf

The grades describe established trees on dry sites. They do not say how much water a young tree needs.
"""
from __future__ import annotations

import pandas as pd

KLAM = {
    1: ("Acer campestre", "Acer negundo", "Acer rubrum", "Ailanthus altissima", "Alnus incana", "Catalpa speciosa",
        "Celtis occidentalis", "Fraxinus angustifolia", "Ginkgo biloba", "Gleditsia triacanthos", "Maackia amurensis",
        "Ostrya carpinifolia", "Pinus nigra", "Pinus sylvestris", "Platanus acerifolia", "Platanus hispanica",
        "Populus alba", "Prunus avium", "Quercus cerris", "Quercus coccinea", "Quercus frainetto", "Quercus macranthera",
        "Quercus pubescens", "Robinia pseudoacacia", "Sophora japonica", "Sorbus aria", "Sorbus domestica",
        "Sorbus latifolia", "Sorbus thuringiaca", "Sorbus torminalis", "Tilia tomentosa", "Ulmus pumila"),
    2: ("Acer platanoides", "Aesculus carnea", "Alnus cordata", "Alnus spaethii", "Betula pendula", "Carpinus betulus",
        "Castanea sativa", "Corylus colurna", "Fraxinus excelsior", "Fraxinus pennsylvanica", "Gymnocladus dioicus",
        "Malus tschonoskii", "Phellodendron amurense", "Picea omorika", "Platanus occidentalis", "Populus berolinensis",
        "Populus tremula", "Pyrus communis", "Pyrus pyraster", "Quercus palustris", "Quercus petraea", "Quercus rubra",
        "Sorbus intermedia", "Tilia cordata", "Tilia euchlora", "Zelkova serrata"),
}
CITY = {
    1: ("Amelanchier laevis", "Amelanchier lamarckii", "Fraxinus ornus", "Juglans regia", "Koelreuteria paniculata",
        "Prunus cerasifera", "Prunus sargentii"),
    2: ("Amelanchier arborea", "Crataegus coccinea", "Crataegus lavallei", "Crataegus prunifolia",
        "Liquidambar styraciflua", "Liriodendron tulipifera", "Quercus robur", "Tilia europaea", "Tilia intermedia"),
    3: ("Acer freemanii", "Aesculus hippocastanum", "Magnolia kobus", "Malus trilobata", "Parrotia persica", "Pyrus calleryana"),
    4: ("Prunus padus", "Sorbus aucuparia", "Ulmus 'Columella'", "Ulmus 'Lobel'", "Ulmus Resista"),
}
GRADE = {name: grade for source in (CITY, KLAM) for grade, names in source.items() for name in names}
SCORE = {1: 0.0, 2: 0.5, 3: 1.0, 4: 1.0}


def species(names: pd.Series) -> pd.Series:
    """Genus and species (or genus and cultivar) without hybrid sign and cultivar: Tilia x europaea 'Pallida' is Tilia europaea."""
    plain = names.astype("string").str.replace(r"\s+[x×]\s+", " ", regex=True).str.split()
    return plain.str[:2].str.join(" ")


def grade(names: pd.Series) -> pd.Series:
    """Grade 1-4 of each tree's species; missing where neither list names it."""
    return species(names).map(GRADE).astype("Float64")


def score(names: pd.Series, unrated: float = 0.5) -> pd.Series:
    """Drought sensitivity between 0 and 1; species on neither list get the middle by default."""
    return grade(names).map(SCORE).astype(float).fillna(unrated)
