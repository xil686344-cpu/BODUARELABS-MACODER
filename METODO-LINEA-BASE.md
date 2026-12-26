# LINEA BASE DI PENSIERO — Metodo "Ruoli, non contenitori" (2026-12-26)

Impostato su richiesta dell'utente dopo il brainstorming trashcan (testa/zombie, ACE).
Frase seme dell'utente, da tenere come regola epistemica:
"Quello che oggi e' fattibile una volta era impossibile: semplicemente non si sapeva ancora come fare, e a volte gli strumenti esistevano gia'."

## Principio zero
Ogni affermazione di impossibilita' va **datata e classificata**. "Non si puo' fare" significa quasi sempre "non si e' trovato il modo con gli strumenti, i driver, i kernel, le API o le idee disponibili in quel momento, in quel tentativo". Solo una minoranza di vincoli e' fisica/logica/giuridica vera. Il limite scritto nei documenti e' spesso la fotografia di un singolo percorso fallito, non una legge.

Corollario operativo: **separa i ruoli dai contenitori.** Testa, corpo, calcolo, memoria, permessi, interfaccia, decisione e trasporto sono ruoli. OS, macchina, telefono, GPU, processo, cartuccia, finestra temporale sono contenitori. Quasi tutti i problemi "impossibili" diventano progettabli quando si chiede: quale ruolo manca, in quale ordine serve, con quali permessi — e solo dopo: in quale contenitore metterlo.

## Parole di attivazione
Se l'utente dice "applica la linea base", "brainstorming vero", "non e' il massimo" o simili, il metodo parte da solo, senza spiegare di nuovo le regole. Se invece chiede una risposta prudente/verificata, si risponde nel modo prudente: il metodo e' uno strumento, non una religione.

## Fasi del metodo
1. **Fissa il problema in una frase; separa fatto da racconto.** Fatti osservati/misurati da una parte; interpretazioni, abitudini e frasi dei documenti dall'altra. Un README che dice "non supportato" e' un dato storico, non un teorema.
2. **Inventario delle categorie.** Elenca i sostantivi trattati come fissi (OS, macchina, testa, permessi, utente, GPU). Per ognuno chiedi: e' un contenitore o un ruolo? Puo' essere spostato, diviso, sequenziato, reso temporaneo?
3. **Classifica i vincoli prima di obbedirgli.**
   - **H (hard)**: fisica, logica, ISA della CPU, banda, calore, vincoli di licenza. Non si aggirano; si aggirano *attorno*, cambiando strada.
   - **E (engineering)**: manca un driver/API/runtime, ma esiste un livello sostituibile (e' il caso ACE: stesso modello, runtime GGML/Vulkan).
   - **C (convenzionale)**: abitudine, un solo tentativo storico, documentazione datata, interfaccia presupposta. Scadenza breve: va ritestato.
   - **I (ignoto)**: non misurato. Non si argomenta: si misura.
   Ogni "X non puo' fare Y" va riscritto cosi': "impossibile con [strumenti] al [data], perche' [tentativo/contesto]".
4. **Divergenza protetta.** Genera varianti con un menu di operazioni, senza bocciarle mentre nascono:
   - inverti (testa/zombie, host/guest, produttore/consumatore);
   - sposta fuori (decisione, UI, permessi, memoria su coda/telefono/altra macchina);
   - dividi in fasi e sequenzia (staffetta tra contenitori, checkpoint a pezzi);
   - sostituisci lo strato che manca (runtime, driver, API, ISA via ricompilazione o GPU come protesi);
   - trapianta una funzione (helper permessi, airlock, capability token);
   - cambia contenitore (cartuccia, seconda macchina, cloud, telefono come organo);
   - rendi il lavoro riprendibile (sezioni, KV salvata, manifest con checksum).
5. **Interfacce prima dei sistemi.** Definisci manifest, token, checksum, code, API e regole di passaggio tra ruoli. Le architetture nascono dalle giunture: se l'interfaccia e' buona, i contenitori diventano intercambiabili.
6. **Convergenza onesta.** Classifica ogni idea per novita', costo del test, rischio dati. Tieni separate le etichette "non provato", "provato coi vecchi strumenti", "impossibile H". Le prime due sono inviti; solo la terza e' un confine.
7. **Prototipo minimo con soglia scritta prima.** Ipotesi in una frase, test piu' piccolo possibile, criterio numerico di successo/fallimento, timebox. Se e' misurabile, la misura chiude la discussione (come per ACE: una generazione cronometrata > dieci opinioni).
8. **Memoria viva degli impossibili datati.** Registra ipotesi scartate con motivo, data e strumenti dell'epoca. Quando gli strumenti cambiano (kernel, driver, modelli, hardware), le voci C/E si riaprono da sole; le H restano confini da aggirare.

## Checklist rapida (8 domande)
1. Qual e' il problema in una frase, senza nomi di prodotti?
2. Quali sostantivi sto trattando come fissi che sono solo ruoli?
3. Ogni vincolo e' H, E, C o I? Qualcuno e' solo "scritto da qualcuno"?
4. Dove abbiamo gia' fatto l'"impossibile"? Qual e' la grammatica di quel trucco (pattern ACE: sostituisci strato, dividi fasi, sposta controllo)?
5. Cosa succede se inverto testa/zombie, host/guest, produttore/consumatore?
6. Cosa succede se sequenzio nel tempo invece di richiedere compresenza?
7. Quali interfaccia/token/checkpoint rendono i contenitori intercambiabili?
8. Qual e' il prototipo minimo che misura questa idea entro domani?

## Anti-pattern da evitare
- Trattare la documentazione come fisica.
- Risolvere il problema dentro il contenitore attuale perche' "si deve".
- Confundere simultaneo con sequenziale (spesso basta la staffetta).
- Dare permessi ampi a un sistema intero invece di capability strette a un job.
- Dibattere senza misura quando una misura piccola esiste.
- Novita' teatrale: architetture barocche senza un test che le distingua dalla fantasia.
- Dimenticare la sicurezza dei dati: originali intatti, un solo scrittore per volume, copie con checksum.

## Esempio gia' vissuto (ACE sul trashcan)
Problema apparente: "ACE-Step non puo' girare su un Mac Pro 2013 senza CUDA/AVX2". Scomposizione: il modello e' un ruolo; PyTorch/CUDA sono solo un contenitore. Invertendo: stesso modello, runtime GGML/Vulkan; dividendo: LM su una D500, DiT sull'altra; spostando fuori: UI e supervisor come servizi separati. Risultato misurato, non opinato. E' la fase 4-7 del metodo applicata per caso felice; ora diventa procedura.

## La frase da ricordare
Non chiedere quale contenitore vince. Chiedi: quali ruoli servono, in che ordine, con quali permessi — e quale contenitore li regge al minor costo, oggi, con gli strumenti di oggi.

Registrato da: tab CleanApp (generatore lsrf8cz59e), il 2026-12-26. Copia breve in `src/VAULT.md` (sezione "Linea base di pensiero").
