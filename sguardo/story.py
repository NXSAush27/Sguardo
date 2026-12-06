"""Testi e storia di SGUARDO (italiano). Tutto il contenuto narrativo e' qui."""

TITLE = "SGUARDO"
TAGLINE = "Ciò che guardi non può muoversi. Ciò che non guardi ti raggiunge."

# Capitoli: id, titolo, sottotitolo, testo d'ingresso (mostrato a schermo)
CHAPTERS_TEXT = [
    ("Il Cortile", "14 maggio, ore 10:30",
     "Un due tre...\n\nSei in piedi nel cortile della scuola di Campo Rotto.\nL'erba è alta. Non ricordi di averla vista così.\nIn fondo, la porta dell'atrio. È chiusa."),
    ("L'Atrio", "ricreazione",
     "L'interno è più freddo del fuori.\nLe luci non sono spente. Sono in attesa."),
    ("Le Aule", "registro di classe",
     "Sette banchi per sette bambini.\nLe lavagne scrivono da sole."),
    ("La Palestra", "la recita",
     "Dovevano fare la recita, oggi.\nSul pavimento hanno disegnato la campana col gesso."),
    ("La Caldaia", "stanza del custode",
     "Sotto la scuola c'è la tua stanza.\nTi aspetta, con la luce accesa, come ogni sera."),
    ("Il Refettorio", "mensa",
     "Sette vassoi. Sette nomi.\nUno di loro ride, ma non è il tipo di riso che si ascolta."),
    ("La Frana", "ala nord",
     "La montagna è venuta giù da questa parte.\nQui non devi guardare. Devi ascoltare."),
    ("Stella", "il muro",
     "Sei tornato nel cortile.\nC'è un muro. Tu sei sotto.\nConta."),
]

# Sottotitoli contestuali (chiave -> testo)
HINTS = {
    "start": "L'erba si muove tutta insieme. Impara il suo ritmo.",
    "eye": "Tieni premuto SPAZIO (o tasto destro) per aprire l'occhio.",
    "eye_touch": "Tieni premuto il pulsante OCCHIO.",
    "opened": "Ciò che guardi non può muoversi.",
    "anom": "Là. Un punto dove l'erba non segue il vento.",
    "warn": "L'Occhio lassù ti ha notato. Chiudi, o ti chiuderà lui.",
    "blink": "L'Occhio ti ha chiuso. Corri.",
    "item": "Premi E per raccogliere.",
    "door": "Serve una chiave.",
    "page": "Una pagina del registro. C'è un nome.",
    "light": "Premi F per la torcia. La luce fa rumore.",
    "behind": "Non puoi guardare dappertutto.",
    "exit_locked": "Non puoi andare via. Mancano ancora delle pagine.",
    "battery": "La torcia si sta spegnendo.",
    "dead": ["Non guardavi.", "Era già lì.", "L'erba non mentiva.", "Hai battuto le palpebre.",
             "Si muoveva solo quando non c'eri."],
    "tag": ["STELLA!", "Sotto di nuovo.", "Tocca a te.", "Conta ancora."],
}

# Note e pagine: id, capitolo, tipo ('page' = pagina registro / 'note' = lore), titolo, testo
NOTES = [
    # --- Cap. 1
    ("n01", 0, "note", "Disegno a pastello",
     "Un uomo altissimo con una torcia in mano. Ha tanti occhi sulla testa, come fiori.\n"
     "Sotto, in stampatello storto:\n«IL BIDELLO CI GUARDA SEMPRE. NON CI PERDE MAI DI VISTA.»\n"
     "Firmato: Nina."),
    ("n02", 0, "note", "Gesso sul selciato",
     "Una riga tirata col gesso lungo il muro. Accanto, sette sagome piccole che fuggono verso di essa.\n"
     "In cima alla riga, un'unica sagoma grande, di spalle.\n«UN DUE TRE STELLA»"),
    ("n03", 0, "note", "Biglietto sotto il sasso",
     "La chiave dell'atrio sta sempre qui, sotto il terzo sasso. Non dirlo ai ragazzi.\n— A.F."),
    # --- Cap. 2
    ("p01", 1, "page", "Registro di classe · NINA",
     "Nina Bertolli, 8 anni.\nLa più coraggiosa. Disegna sempre il bidello con troppi occhi e dice che è un complimento.\n"
     "Presente. Presente. Presente. Presente. Presente.\nOggi: ———"),
    ("n04", 1, "note", "Quaderno del custode · 11 maggio",
     "Piove da tre giorni. La collina sopra il paese ha cominciato a parlare: di notte scricchiola.\n"
     "Ho detto al sindaco. Mi ha detto che la scuola ha cent'anni e ha visto di peggio.\n"
     "Ricreazione 10:30. Li conto all'uscita e li conto al rientro. Sempre sette."),
    ("n05", 1, "note", "Avviso sulla porta",
     "SI AVVISA CHE LA SCUOLA RIMARRÀ CHIUSA DA LUNEDÌ PER LAVORI DI CONSOLIDAMENTO.\n"
     "Il timbro del Comune è del 16 maggio. Qualcuno ha scritto a penna sotto:\n«troppo tardi»"),
    # --- Cap. 3
    ("p02", 2, "page", "Registro di classe · TOMMASO",
     "Tommaso Greco, 9 anni.\nParla poco. Conta tutto: le finestre, i gradini, i passi.\nNon corre mai: dice che i passi sono contati e non vanno sprecati.\nOggi: ———"),
    ("p03", 2, "page", "Registro di classe · GIULIA",
     "Giulia Sarti, 7 anni.\nRide per prima e per ultima. Ha perso un dente giovedì e l'ha nascosto per fare la fata.\nOggi: ———"),
    ("p04", 2, "page", "Registro di classe · PIETRO",
     "Pietro Valli, 10 anni.\nIl più grande. Protegge gli altri. Si mette sempre per ultimo nella fila.\nOggi: ———"),
    ("n06", 2, "note", "Lettera della maestra Elena",
     "Al Signor Sindaco. Le scrivo per la terza volta.\nLa parete nord trasuda e c'è una crepa che non c'era. Ho paura per i bambini.\n"
     "Domani scenderò in paese a telefonare personalmente. Il custode, Aldo, li terrà d'occhio fino al mio ritorno.\n— E. Rossi"),
    ("n07", 2, "note", "Lavagna",
     "Sulla lavagna, con il gesso, in una calligrafia infantile e in una da adulto sovrapposte:\n«GUARDALI»\n«NON GUARDARLI»\n«GUARDALI»"),
    # --- Cap. 4
    ("p05", 3, "page", "Registro di classe · SARA",
     "Sara Monti, 8 anni.\nCanta sempre. Doveva fare la stella cometa nella recita. Ha fatto le prove tutta la settimana davanti al bidello.\nOggi: ———"),
    ("p06", 3, "page", "Registro di classe · MATTEO",
     "Matteo Zanni, 6 anni (il più piccolo).\nTutti lo chiamano Teo. Non vuole mai stare 'sotto', perché ha paura di restare solo col muro.\nOggi: ———"),
    ("n08", 3, "note", "Copione della recita",
     "«La stella cometa non si ferma mai. Ma se qualcuno la guarda, per un attimo si ferma.»\nA margine, a matita: «Aldo, tu fai il re che guarda il cielo. Non devi dire niente, solo guardare.»"),
    ("n09", 3, "note", "Campana col gesso",
     "1 2 3 4 5 6 7 8 9 10 — CIELO.\nSulla casella del 10 qualcuno ha scritto, piano:\n«chi arriva al cielo non torna più sotto.»"),
    # --- Cap. 5
    ("n10", 4, "note", "Diario del custode · 3 marzo",
     "Maria è morta un anno fa oggi. Non abbiamo avuto figli.\nLa scuola è l'unico posto dove la casa fa rumore.\nQuesti sette sono tutto ciò che ho da contare."),
    ("n11", 4, "note", "Diario del custode · 14 maggio, mattina",
     "Stamattina il cane ha ululato verso la collina. Ho detto ai bambini di giocare in cortile, il più lontano possibile dal muro nord.\n"
     "Faremo 'un due tre stella'. Faccio io 'sotto'.\nSe conto abbastanza forte, forse il rumore di sopra non lo sentono."),
    ("n12", 4, "note", "Vecchia radio",
     "Dalla radio rotta, tra il fruscio, una voce di donna: «...tre dispersi... sette... non c'è più nessuno in grado...»\nLa radio si spegne da sola."),
    # --- Cap. 6
    ("p07", 5, "page", "Registro di classe · LORENZO",
     "Lorenzo Pini, 9 anni.\nLo scherzoso. Si nasconde ovunque. Il bidello lo trova sempre, e lui fa finta di spaventarsi.\nOggi: ———"),
    ("n13", 5, "note", "Vassoio n. 7",
     "Sul vassoio, un tovagliolo con scritto a pennarello:\n«Aldo non mangia mai con noi. Allora noi mangiamo con Aldo.»"),
    ("n14", 5, "note", "Ritaglio di giornale",
     "«FRANA SU CAMPO ROTTO — Ricerche nella notte. Sette alunni e un custode dispersi sotto le macerie della scuola elementare. "
     "I soccorritori hanno calato una sonda con telecamera attraverso un varco di venti centimetri.»\nLa data è tagliata."),
    ("n15", 5, "note", "Registro delle presenze, ultima riga",
     "14 maggio — presenti: Nina, Tommaso, Giulia, Pietro, Sara, Matteo, Lorenzo.\nIl custode ha aggiunto una riga a mano:\n«Aldo: …»  Il resto è cancellato."),
    # --- Cap. 7
    ("n16", 6, "note", "Cappotto appeso a una trave",
     "Un cappotto da lavoro, grigio. Sul bavero, un cartellino: «A. FERRI — CUSTODE».\nDentro la tasca, una torcia spenta. Sulla trave, accanto, hai appeso tu le chiavi. Le conosci.\nSono calde."),
    ("n17", 6, "note", "Rumore dall'alto",
     "Dalla terra sopra la tua testa: un raschio, un tonfo, una voce lontanissima.\n«…senti? …di qua! …c'è qualcuno?!»\nTi dici che è l'Occhio. Ti dici che è sempre stato l'Occhio."),
    ("n18", 6, "note", "Orologio fermo",
     "L'orologio dell'atrio segna le 10:51. Non era la ricreazione che finiva alle 10:50?\nIl vetro è crepato. L'ora non è cambiata. Non sei mai rientrato."),
]

# --- Finale
FINAL_LINES = [
    "Sei sotto. Faccia al muro.",
    "Non ti sei mai voltato. Questo è il gioco: se ti volti, si fermano.",
    "Settimane? Giorni? Hai guardato per tutto il tempo. Non hai mai lasciato che arrivassero.",
]
CHILD_NAMES = ["Nina", "Tommaso", "Giulia", "Pietro", "Sara", "Teo", "Lorenzo"]
CHILD_ARRIVE = {
    "Nina": "Nina: «Ti sei fatto vecchio, bidello.»",
    "Tommaso": "Tommaso: «Ti ho contato i passi. Sono sempre tanti.»",
    "Giulia": "Giulia: «Ho ancora il dente. Lo vuoi?»",
    "Pietro": "Pietro: «Sono arrivato ultimo. Come sempre.»",
    "Sara": "Sara: «Hai visto? Ho fatto la stella cometa.»",
    "Teo": "Teo: «Non ho avuto paura. C'eri tu.»",
    "Lorenzo": "Lorenzo: «Eccomi. Mi hai trovato.»",
}
FINAL_TOUCH = "STELLA!"
EYE_VOICE = [
    "…ssst… lo senti?",
    "…respira! Respira ancora!",
    "…c'è qualcuno? Se ci senti, apri gli occhi…",
]

ENDING_A_TITLE = "APRI GLI OCCHI"
ENDING_A = (
    "Per cinquantadue ore, la sonda ha visto soltanto polvere.\n"
    "Poi, nell'obiettivo, un occhio si è aperto.\n\n"
    "«È vivo. L'ho visto. È vivo!»\n\n"
    "Aldo Ferri, 61 anni, custode, è l'unico sopravvissuto al crollo della scuola elementare di Campo Rotto.\n"
    "Sette banchi vuoti. Sette nomi. Li ha ripetuti tutti, ai soccorritori, uno per uno, "
    "prima di perdere i sensi.\n\n"
    "Il gioco non è finito: era solo il suo turno di smettere di contare.\n\n"
    "Ora vivi per loro. Conta fino a dieci.\nPoi voltati."
)
ENDING_B_TITLE = "STELLA"
ENDING_B = (
    "Tengono la tua mano. Nessuno ha fretta.\n\n"
    "Lassù, la sonda continua a guardare nel buio.\nNon vede più nessuno.\n\n"
    "Il cortile è pieno di luce.\nUn due tre.\n\n"
    "Stella."
)

CREDITS = ("SGUARDO\nun gioco di caratteri\n\nPer chi ha dovuto contare\ned è tornato a casa solo.")
