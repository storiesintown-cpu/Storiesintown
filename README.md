# In This Town – fabbrica automatica di video

Ogni giorno GitHub Actions crea un video di 62–70 secondi in inglese (stile a blocchi). Te lo manda su Telegram, tu premi ✅ e viene pubblicato su YouTube Shorts (e su Instagram e TikTok quando li attivi).

- **Formato fisso:** ogni video dura più di 1 minuto, così lo stesso file vale per Shorts, TikTok (che paga solo i video sopra il minuto) e Reels.
- **Schema delle storie:** 1 · 1 · 3 · 1 · 1 · 2. Una storia singola, un'altra singola, una serie in 3 parti, due singole, una serie in 2 parti, e poi si ricomincia. Le parti 2 e 3 si aprono con un recap veloce ("PREVIOUSLY…"), in alto c'è l'etichetta "PART 2/3". Alla fine di ogni parte non finale il protagonista chiede di commentare "PART 2" (o "PART 3"); la richiesta compare anche nel cartello finale e nella descrizione.
- **Ordine:** le parti di una serie escono in ordine, una per volta.

## Come è fatto

| Cartella / file | Cosa fa |
| --- | --- |
| `engine/render.py` | Motore video: città a blocchi, 13 personaggi, 11 azioni, 5 espressioni, giorno/tramonto/notte, pioggia/neve, strada/parco, autobus/auto, voce, sottotitoli, musica |
| `data/stories/` | Le storie (JSON). Le prime 3 sono già scritte (5 video) |
| `writer/prompt.md` | Le regole con cui Claude scrive le storie |
| `pipeline/produce.py` | Crea il prossimo video e lo manda su Telegram |
| `pipeline/poll.py` | Legge i pulsanti di Telegram e pubblica |
| `pipeline/publish_*.py` | Caricamento su YouTube, Instagram, TikTok |
| `config.json` | Video al giorno, piattaforme attive, impostazioni |
| `.github/workflows/` | Gli orari: produzione 3 volte al giorno, controllo dei pulsanti ogni 30 minuti, rinnovo dei token Instagram ogni mese |

## Account ed email

| Cosa | Con quale account |
| --- | --- |
| Canale YouTube, Google Cloud (API), TikTok, Instagram | La **nuova email per i social** |
| AdSense (pagamenti YouTube) | È uno solo per persona: se ne hai già uno, collega quello; altrimenti crealo con l'email social |
| Repository GitHub | Il tuo account **Yundial** (repository privato) |
| Bot Telegram | Il tuo Telegram personale |
| Claude | Resta sull'account attuale. I collegamenti si fanno con login separati, quindi l'email di Claude non conta |

## Configurazione (una volta sola, circa 1 ora)

### 1. Repository

- [ ] Crea su GitHub (account Yundial) un repository **privato** vuoto chiamato `in-this-town`.
- [ ] Il modo più facile: dimmelo in chat e lo riempio io con questi file. In alternativa, caricali tu con "Add file → Upload files".

### 2. Bot Telegram

- [ ] Su Telegram scrivi a **@BotFather** → `/newbot` → scegli nome e username → copia il token.
- [ ] Scrivi "ciao" al tuo nuovo bot, poi apri `https://api.telegram.org/bot<TOKEN>/getUpdates` e copia il numero dentro `"chat":{"id": ...}`.
- [ ] Su GitHub, nel repository: Settings → Secrets and variables → Actions → New repository secret. Crea `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`.

### 3. YouTube (con l'email social)

- [ ] Crea il canale YouTube con l'email social.
- [ ] Vai su console.cloud.google.com → nuovo progetto → "API e servizi" → abilita **YouTube Data API v3**.
- [ ] Apri la schermata di consenso OAuth: tipo **Esterno**, poi stato di pubblicazione **In produzione**. Non lasciarla "In test": in quella modalità il token scade dopo 7 giorni.
- [ ] Credenziali → Crea credenziali → ID client OAuth → tipo **Applicazione web** → URI di reindirizzamento: `https://developers.google.com/oauthplayground`. Copia ID client e secret nei segreti `YT_CLIENT_ID` e `YT_CLIENT_SECRET`.
- [ ] Apri developers.google.com/oauthplayground → ⚙️ → "Use your own OAuth credentials" → incolla ID e secret → nel campo scope scrivi `https://www.googleapis.com/auth/youtube.upload` → Authorize. Entra con l'email social e scegli il canale; alla schermata "app non verificata" premi Avanzate → Continua. Poi premi "Exchange authorization code for tokens" e copia il **Refresh token** nel segreto `YT_REFRESH_TOKEN`.
- [ ] Al primo video controlla se su YouTube risulta pubblico. Se il bot scrive "PRIVATO", compila il modulo di verifica "YouTube API Services – Audit and Quota Extension".
- [ ] `made_for_kids` in `config.json` è impostato su `false`, perché le storie sono pensate per ragazzi e adulti. Cambialo solo se decidi di rivolgerti ai bambini: è una dichiarazione obbligatoria verso YouTube.

### 4. Storie nuove

Dopo le prime 5 serve chi scriva le storie. Due strade:

- **A – gratis:** chiedimi di creare l'attività programmata settimanale. Il prompt è in `writer/scheduled_task.md`: ogni lunedì scrivo 7 storie, le controllo e le carico nel repository.
- **B – automatica:** crea una chiave su console.anthropic.com e salvala nel segreto `ANTHROPIC_API_KEY`. Il robot scrive da solo quando la coda scende sotto i 4 video (pochi centesimi a storia).

### 5. Instagram (facoltativo, quando vuoi)

- [ ] Account Instagram con l'email social, trasformato in **account professionale (Creator)**.
- [ ] Vai su developers.facebook.com → crea un'app → caso d'uso "Instagram API" con **login Instagram** → aggiungi il tuo account Instagram → genera il token. Salvalo in `IG_ACCESS_TOKEN` e l'ID dell'account in `IG_USER_ID`.
- [ ] Su GitHub: Settings → Developer settings → Fine-grained token, limitato al repository `in-this-town`, con permesso **Secrets: Read and write**. Salvalo nel segreto `GH_PAT`: serve a rinnovare da solo il token di Instagram ogni mese.
- [ ] In `config.json` imposta `"instagram": true`.

### 6. TikTok (più avanti)

- [ ] Account TikTok con l'email social.
- [ ] Su developers.tiktok.com crea un'app con Login Kit e Content Posting API (Direct Post), poi chiedi la verifica (audit).
- [ ] Finché la verifica non arriva, i post via API restano privati. Il bot quindi ti ricorda di caricarli a mano: il video è già nella chat, tu salvi e pubblichi.
- [ ] Dopo l'approvazione: segreti `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN` e `"tiktok": true`.

### 7. Prima prova

Actions → **produce** → Run workflow. Entro 5 minuti ti arriva il primo video su Telegram.

## Uso quotidiano

- **✅ Pubblica:** entro 30 minuti il video va online e ti arrivano i link più il testo pronto per TikTok/Instagram.
- **🔁 Rifai:** rigenera la stessa storia con una variante.
- **❌ Scarta:** salta l'intera storia. Per le parti 2 e 3 di una serie già iniziata usa 🔁, non ❌.
- **Comandi:** `/stato` mostra la coda; `/nuovo` crea subito il prossimo video, anche oltre il limite giornaliero.
- **Quantità:** il numero di video al giorno si cambia in `config.json` (`videos_per_day`). Consigliati 1–3.

## Costi

- GitHub Actions: rientra nei 2.000 minuti gratuiti mensili di un repository privato, con 1–2 video al giorno.
- Telegram, YouTube API, Instagram API, Piper (voce): gratis.
- Unico costo facoltativo: l'API di Claude (strada B).
