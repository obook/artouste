"""
arcachon
Bassin d'Arcachon et son arrière-pays : de la côte atlantique et du Cap Ferret
à l'ouest jusqu'à Marcheprime à l'est (vers Bordeaux), et de Lège / Arès au nord
jusqu'à Biscarrosse et ses étangs au sud. Bord de mer : l'océan, le bassin et
les grands étangs (Cazaux-Sanguinet) sont aplanis en eau unie.
"""

ZONE = {
    "bbox": (-1.28, -0.83, 44.36, 44.80),
    "recolor_sea": True,
    "start": (-1.111, 44.596),  # aérodrome de La Teste, replat boisé loin de l'eau
    "start_heading": 330,       # N30°O : face à Arcachon et au bassin
    "grid": 1024,      # mailles ~34,9 m au lieu de ~69,7 m (défaut 512)
    "ortho_px": 5000,  # ortho ~9,8 m/px au lieu de ~24 (limite serveur IGN : 5010)
    "title": "bassin d'Arcachon (Cap Ferret, Biscarrosse, Marcheprime)",
    "landmarks": [
        ("Arcachon", -1.1683, 44.6586),
        ("Cap Ferret", -1.2486, 44.6336),
        ("Dune du Pilat", -1.2114, 44.5886),
        ("La Teste-de-Buch", -1.1450, 44.6314),
        ("Gujan-Mestras", -1.0697, 44.6361),
        ("Biganos", -0.9768, 44.6422),  # mairie
        ("Audenge", -1.0186, 44.6839),
        ("Andernos-les-Bains", -1.1044, 44.7436),
        ("Arès", -1.1392, 44.7686),
        ("Marcheprime", -0.8538, 44.6920),  # mairie
        ("Biscarrosse", -1.1664, 44.3936),
        ("Biscarrosse-Plage", -1.2505, 44.4450),
        # Lieux ajoutés (coordonnées IGN, île et lac recoupés OpenStreetMap).
        ("Île aux Oiseaux", -1.1780, 44.6985),
        ("Banc d'Arguin", -1.2430, 44.5855),
        ("Le Teich", -1.0211, 44.6347),  # mairie
        ("Lège-Cap-Ferret", -1.1465, 44.7926),  # mairie (Lège-Bourg, siège de la commune)
        ("Sanguinet", -1.0763, 44.4837),  # mairie
        ("Lac de Cazaux", -1.1453, 44.4779),
        ("Wharf de La Salie", -1.2563, 44.5157),
        # Est de la carte (forêt landaise), resté sans repère : bourgs relevés
        # sur OpenStreetMap, lieux-dits sur le géocodeur IGN.
        ("Lugos", -0.8827, 44.4816),
        ("La Gare de Lugos", -0.9581, 44.4504),
        ("Salles", -0.8700, 44.5509),
        ("Mios", -0.9349, 44.6045),
        ("Blagon", -0.9313, 44.7795),
    ],
    # Coordonnées relevées sur Google Maps, complétées au géocodeur IGN et
    # OpenStreetMap.
    "helipads": [
        ("Aérodrome de La Teste", -1.116442178115823, 44.596643236436016),
        ("Hôpital Jean-Hameau (La Teste-de-Buch)", -1.1138, 44.6132),
        ("Base aérienne 120 (Cazaux)", -1.1510, 44.5421),
        ("Port d'Arcachon", -1.150636, 44.662651),  # pelouse de l'esplanade
        ("Jetée de Bélisaire (Cap Ferret)", -1.2383, 44.6565),
        ("Port d'Andernos-les-Bains", -1.1111, 44.7449),
        # Hélistation officielle absente du relevé OpenStreetMap d'origine
        # (IGN BD TOPO, couche aerodrome, nature Héliport).
        ("Clinique Wallerstein (Arès)", -1.13148, 44.75323),
        # Aérodromes et sites de posé relevés dans l'IGN BD TOPO (couche
        # aerodrome) et OpenStreetMap (aeroway=helipad, emergency=landing_site).
        ("Aérodrome d'Andernos-les-Bains (LFCD)", -1.0662895002912385, 44.75516912510579),
        ("Aérodrome de Biscarrosse-Parentis (LFBS)", -1.1270578314479847, 44.36955791061478),
        ("Hydrobase des Hourtiquets (Biscarrosse)", -1.2063513959076886, 44.376891665429525),
        ("Biscarrosse-Plage, poste de secours central", -1.255388769688091, 44.44645861343559),
        ("Biscarrosse, plage du Vivier", -1.253821602514884, 44.458588418475806),
        ("Cap Ferret, plage de l'Horizon", -1.2585678935813416, 44.654144758778564),
        ("Cazaux-Lac", -1.164970, 44.527078),
        ("Plage de Navarrosse sud (Biscarrosse)", -1.262532, 44.396705),
        ("Plage de Navarrosse nord (Biscarrosse)", -1.251763, 44.413730),
        ("Stade municipal de Biganos", -0.9758701841160952, 44.63889430588993),
        ("Stade Paulon (Mios)", -0.8639513914111596, 44.64928443282601),
        ("Stade de Biscarrosse", -1.1591102596659928, 44.41553292143619),
        ("Caserne de pompiers de Mios", -0.932771759996623, 44.60125097252511),
        ("Stade de Salles", -0.8810207034502775, 44.549450647143715),
        ("Terrain de Marcheprime", -0.859225023446552, 44.68924725939194),
        ("Caserne de pompiers de Sanguinet", -1.0716792576742467, 44.475173302466075),
        ("Parking du Teich", -1.0199949092663843, 44.6365843528341),
        ("Plage nord (Biscarrosse)", -1.246933, 44.431299),
    ],
    # Zones sans végétation (nom, lon, lat, rayon_m) : les pistes et bandes
    # enherbées des aérodromes sont vertes dans l'ortho et seraient sinon
    # boisées. Rayon à ajuster visuellement.
    "exclusions": [
        ("Aérodrome de La Teste-de-Buch (LFCH)", -1.1117, 44.5942, 550),
        ("Phare du Cap Ferret", -1.248818, 44.645967, 12),
    ],
    # Balise HAPI (indicateur de pente d'approche pour hélicoptère, voir
    # media/gt_installation_hapi.pdf) sur le pad de départ. Azimut = cap de
    # départ (aucune piste réelle recensée ici, contrairement à Dax) ; pente
    # 6 % : valeur usuelle pour une hélistation.
    "hapi": [
        ("Aérodrome de La Teste", -1.116442178115823, 44.596643236436016, 330, 6),
    ],
}
