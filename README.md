# Connettore FTP Cumulativo - Dal Ben Abbigliamento

Connettore FTP automatizzato che sincronizza file CSV (vendite, pagamenti, movimenti magazzino, acquisti) da server FTP a database PostgreSQL con tracciamento duplicati e deploy su Google Cloud Functions.

## Funzionalità

- **Sincronizzazione automatica**: Download di file CSV da cartelle FTP specifiche
- **Prevenzione duplicati**: Tracciamento dei file già importati
- **Elaborazione batch**: Import ottimizzato con batch configurabili
- **Supporto TLS**: Connessioni FTP sicure
- **Schemi dedicati**: Organizzazione dati in schema `vendite`, `magazzino` e `analytics`
- **Deploy cloud**: Compatibile con Google Cloud Functions

## Struttura Dati

### Cartelle FTP → Tabelle Database
- `SALES_EXPORT` → `vendite.vendite`
- `SALES_PAYMENTS_EXPORT` → `vendite.pagamenti` 
- `MOVEMENTS_EXPORT` → `magazzino.movimenti`
- `PURCHASE_EXPORT` → `magazzino.acquisti`

### Schemi PostgreSQL
- **vendite**: Vendite e pagamenti
- **magazzino**: Movimenti e acquisti
- **analytics**: Tracciamento file importati

## Configurazione

Tutte le configurazioni sono gestite tramite variabili d'ambiente:

### FTP
```env
FTP_HOST=your-ftp-host.com
FTP_USER=your-username
FTP_PASSWORD=your-password
FTP_TLS=true
FTP_TIMEOUT=30
```

### PostgreSQL
```env
host=your-db-host
port=5432
dbname=your-database
user=your-username
password=your-password
```

### Performance
```env
BATCH_SIZE=100000
```

## Deploy

### Google Cloud Functions
```bash
gcloud functions deploy sync \
  --runtime python39 \
  --trigger-http \
  --allow-unauthenticated \
  --set-env-vars FTP_HOST=...,FTP_USER=...,FTP_PASSWORD=...
```

### Locale
```bash
pip install -r requirements.txt
python main.py
```

## Monitoraggio

- **Log strutturati**: Informazioni dettagliate su import e errori
- **Tracciamento file**: Tabella `analytics.imported_files` per audit
- **Gestione errori**: Rollback automatico in caso di fallimenti

## Sicurezza

- ✅ Nessuna credenziale hardcoded
- ✅ Configurazione via variabili d'ambiente
- ✅ Connessioni TLS supportate
- ✅ Gestione errori e rollback transazioni