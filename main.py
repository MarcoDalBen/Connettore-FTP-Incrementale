import os
import ftplib
import psycopg2
import logging
from typing import List, Set, Optional
import tempfile
from datetime import datetime
from io import StringIO
import functions_framework
from flask import jsonify  # usato solo per formattare la risposta
import requests
import csv


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FTPConnector:
    def __init__(self):
        # leggi TUTTO da env (niente hardcode!)
        self.ftp_config = {
            'host': os.getenv('FTP_HOST'),
            'username': os.getenv('FTP_USER'),
            'password': os.getenv('FTP_PASSWORD'),
            'use_tls': os.getenv('FTP_TLS', 'false').lower() == 'true',
            'timeout': int(os.getenv('FTP_TIMEOUT', '30')),
        }
        self.pg_config = {
            "host": os.getenv("host"),
            "port": os.getenv("port"),
            "dbname": os.getenv("dbname"),
            "user": os.getenv("user"),
            "password": os.getenv("password")
        }
        self.folder_mapping = {
            'SALES_EXPORT': 'vendite.vendite',
            'SALES_PAYMENTS_EXPORT': 'vendite.pagamenti',
            'MOVEMENTS_EXPORT': 'magazzino.movimenti',
            'PURCHASE_EXPORT': 'magazzino.acquisti'
        }
        # Colonne (tutte text) per le nuove tabelle, in minuscolo
        self.table_columns = {
            'vendite.vendite': [
                'branch_code','branch_description','branch_subtype','branch_type','barcode','document_number','doc_number_digital','document_id','currency_symbol','currency','register_code','printer_serial','printer_taxation','printer_z_report','printer_receipt_number','year','document_status','document_type','document_type_description','cause','cause_description','note','document_date','movement_date','cancel_date','confirmation_date_order','customer_delivery_date','delivery_date','delivery_limit_date','refund_date','withdrawal_date','cashback_total_amount','tax_free_data','tax_free_number','discount_reason_description','discount_reason','discount_type','discount_perc','discount_amount','promo_discount','discount_with_vat','rebates','total_discount','tailor_code','tailor_description','tailor_delivery_date','tailor_cost','taxable_income','total_amount','total_quantity','card_barcode','client_code','client_phone_number','points_balance','points_earned','points_previous','billing_address','billing_city','billing_client_code','billing_company_name','billing_country','billing_denomination','billing_email','billing_is_company','billing_name','billing_pec','billing_province','billing_sdi_code','billing_surname','billing_vat_code','billing_zip_code','sectional','seller_code','seller_description','payment_description','payment','row_number','item_barcode','original_barcode','item_type','item_sub_type','item_code','description','cancel_date_row','customer_delivery_date_row','note_row','return_reason_description','return_reason_note','season_code','season_description','seller_code_row','seller_description_row','discount_type_row','discount_reason_row','discount_amount_row','discount_perc_row','discount_row_total_amount','discount_total_amount','discount_with_vat_row','price_list','unit_price','original_price','price_forcing_reason','currency_symbol_row','quantity','row_taxable_income','row_total','row_vat','tax_rate','vat_code','dimension1','dimension2','dimension3','dimension4','dimension5','dimension_description1','dimension_description2','dimension_description3','dimension_description4','dimension_description5','dimension_group1','dimension_group2','dimension_group3','dimension_group4','dimension_group5','dimension_type1','dimension_type2','dimension_type3','dimension_type4','dimension_type5','hierarchy_description_level1','hierarchy_description_level2','hierarchy_description_level3','hierarchy_description_level4','hierarchy_description_level5','hierarchy_description_level6','hierarchy_description_level7','hierarchy_description_level8','hierarchy_description_level9','hierarchy_description_level10','hierarchy_level1','hierarchy_level2','hierarchy_level3','hierarchy_level4','hierarchy_level5','hierarchy_level6','hierarchy_level7','hierarchy_level8','hierarchy_level9','hierarchy_level10','attribute_level1','attribute_level2','attribute_level3','attribute_level4','attribute_level5','attribute_level6','attribute_level7','attribute_level8','attribute_level9','attribute_level10','attribute_description_level1','attribute_description_level2','attribute_description_level3','attribute_description_level4','attribute_description_level5','attribute_description_level6','attribute_description_level7','attribute_description_level8','attribute_description_level9','attribute_description_level10','tailor_cost_row','tailor_code_row','tailor_delivery_date_row','tailor_description_row','tailor_note','tailor_product_barcode','tailor_product_code','tailor_product_description','create_date','last_update'
            ],
            'vendite.pagamenti': [
                'branch_code','branch_description','branch_subtype','branch_type','barcode','document_number','doc_number_digital','document_id','currency_symbol','currency','register_code','printer_serial','printer_taxation','printer_z_report','printer_receipt_number','year','document_status','document_type','document_type_description','cause','cause_description','note','document_date','movement_date','cancel_date','confirmation_date_order','customer_delivery_date','delivery_date','delivery_limit_date','refund_date','withdrawal_date','cashback_total_amount','tax_free_data','tax_free_number','discount_reason_description','discount_reason','discount_type','discount_perc','discount_amount','promo_discount','discount_with_vat','rebates','total_discount','tailor_code','tailor_description','tailor_delivery_date','tailor_cost','taxable_income','total_amount','total_quantity','card_barcode','client_code','client_phone_number','points_balance','points_earned','points_previous','billing_address','billing_city','billing_client_code','billing_company_name','billing_country','billing_denomination','billing_email','billing_is_company','billing_name','billing_pec','billing_province','billing_sdi_code','billing_surname','billing_vat_code','billing_zip_code','sectional','seller_code','seller_description','payment_description','payment','channel','change','payment_barcode','payment_code','payment_desc','payment_type','amount','rounding_amount','create_date','last_update'
            ],
            'magazzino.movimenti': [
                'entity_code','entity_description','addressee_type','addressee','addressee_description','addressee_address','sender_address','sender','sender_description','client_code','subject_denomination','branch_code_transfer','billing_client_code','billing_denomination','entity_location','entity_location_description','document_barcode','document_number','transport_document','document_id','document_status','document_cause','document_cause_description','cause_sign','document_cause_rel','document_cause_rel_description','document_type','document_type_description','document_type_rel','document_type_rel_description','document_number_supplier','document_delivery_external','document_date','total_packages','movement_date','movement_datetime','conversion_rate_company','conversion_rate_site','conversion_rate','discount_total_amount','company_currency','site_currency','currency','unit_price','invoice_price','purchase_price','row_number','item_barcode','item_code','item_description','dimension_description1','dimension_description2','dimension_description3','dimension_description4','dimension_description5','dimension_group1','dimension_group2','dimension_group3','dimension_group4','dimension_group5','dimension_level1','dimension_level2','dimension_level3','dimension_level4','dimension_level5','dimension_type1','dimension_type2','dimension_type3','dimension_type4','dimension_type5','quantity','quantity_adjusted','quantity_arrived_store','quantity_arrived_supplier','quantity_avilable','quantity_committed','quantity_invoiced','quantity_on_delivery','quantity_order_purchase','quantity_order','quantity_receipted_returned','quantity_receipted','quantity_returned','quantity_stock','quantity_transfered','quantity_arrived_warehouse','quantity_canceled','quantity_exit','quantity_order_transfer','quantity_riassort','tax_rate','taxable_value','vat_code','vat_code_description','vat_type_description','row_total','row_vat','average_cost','total_invoice_amount','total_purchase_amount','status','user_update','last_update','create_date','user_create','document_external','doc_number_digital','note'
            ],
            'magazzino.acquisti': [
                'document_number','order_year','branch_code','branch_description','supplier_branch','supplier_code','supplier_reference','buyer_code','document_status','confirmation_date_order','delivery_date','document_delivery_external','customer_delivery_date','delivery_limit_date','order_date','note','discount1','discount2','discount3','discount4','discount5','currency_symbol','currency','row_number','barcode','item_type','item_sub_type','item_code','description','note_row','season_code','season_description','price_purchase_taxable','price_invoice_taxable','price_sale','quantity','discount1_row','discount2_row','discount3_row','discount4_row','discount5_row','dimension1','dimension2','dimension3','dimension4','dimension5','dimension_description1','dimension_description2','dimension_description3','dimension_description4','dimension_description5','dimension_group1','dimension_group2','dimension_group3','dimension_group4','dimension_group5','dimension_type1','dimension_type2','dimension_type3','dimension_type4','dimension_type5','hierarchy_description_level1','hierarchy_description_level2','hierarchy_description_level3','hierarchy_description_level4','hierarchy_description_level5','hierarchy_description_level6','hierarchy_description_level7','hierarchy_description_level8','hierarchy_description_level9','hierarchy_description_level10','hierarchy_level1','hierarchy_level2','hierarchy_level3','hierarchy_level4','hierarchy_level5','hierarchy_level6','hierarchy_level7','hierarchy_level8','hierarchy_level9','hierarchy_level10','attribute_level1','attribute_level2','attribute_level3','attribute_level4','attribute_level5','attribute_level6','attribute_level7','attribute_level8','attribute_level9','attribute_level10','attribute_description_level1','attribute_description_level2','attribute_description_level3','attribute_description_level4','attribute_description_level5','attribute_description_level6','attribute_description_level7','attribute_description_level8','attribute_description_level9','attribute_description_level10','create_date','last_update','document_barcode'
            ]
        }
        self.ftp = None
        self.db_conn = None

    def connect_ftp(self):
        if self.ftp_config.get('use_tls'):
            ftp = ftplib.FTP_TLS(timeout=self.ftp_config['timeout'])
        else:
            ftp = ftplib.FTP(timeout=self.ftp_config['timeout'])
        ftp.connect(self.ftp_config['host'])
        ftp.login(self.ftp_config['username'], self.ftp_config['password'])
        if isinstance(ftp, ftplib.FTP_TLS):
            try: ftp.prot_p()
            except Exception: pass
        ftp.set_pasv(True)
        self.ftp = ftp
        logger.info("Connesso al server FTP")

    def connect_db(self):
        self.db_conn = psycopg2.connect(
            host=self.pg_config['host'],
            port=self.pg_config['port'],
            database=self.pg_config['dbname'],
            user=self.pg_config['user'],
            password=self.pg_config['password']
        )
        self.db_conn.autocommit = False
        logger.info("Connesso a PostgreSQL")

    def create_tables(self) -> None:
        """Crea tutte le tabelle necessarie se non esistono"""
        try:
            cursor = self.db_conn.cursor()
            
            # Crea gli schemi
            cursor.execute("CREATE SCHEMA IF NOT EXISTS vendite")
            cursor.execute("CREATE SCHEMA IF NOT EXISTS magazzino")
            cursor.execute("CREATE SCHEMA IF NOT EXISTS analytics")
            
            # Crea le tabelle di destinazione (solo text columns)
            tables_sql = [
                # vendite.vendite
                """
                CREATE TABLE IF NOT EXISTS vendite.vendite (
                  branch_code text, branch_description text, branch_subtype text, branch_type text, barcode text, document_number text, doc_number_digital text, document_id text, currency_symbol text, currency text, register_code text, printer_serial text, printer_taxation text, printer_z_report text, printer_receipt_number text, year text, document_status text, document_type text, document_type_description text, cause text, cause_description text, note text, document_date text, movement_date text, cancel_date text, confirmation_date_order text, customer_delivery_date text, delivery_date text, delivery_limit_date text, refund_date text, withdrawal_date text, cashback_total_amount text, tax_free_data text, tax_free_number text, discount_reason_description text, discount_reason text, discount_type text, discount_perc text, discount_amount text, promo_discount text, discount_with_vat text, rebates text, total_discount text, tailor_code text, tailor_description text, tailor_delivery_date text, tailor_cost text, taxable_income text, total_amount text, total_quantity text, card_barcode text, client_code text, client_phone_number text, points_balance text, points_earned text, points_previous text, billing_address text, billing_city text, billing_client_code text, billing_company_name text, billing_country text, billing_denomination text, billing_email text, billing_is_company text, billing_name text, billing_pec text, billing_province text, billing_sdi_code text, billing_surname text, billing_vat_code text, billing_zip_code text, sectional text, seller_code text, seller_description text, payment_description text, payment text, row_number text, item_barcode text, original_barcode text, item_type text, item_sub_type text, item_code text, description text, cancel_date_row text, customer_delivery_date_row text, note_row text, return_reason_description text, return_reason_note text, season_code text, season_description text, seller_code_row text, seller_description_row text, discount_type_row text, discount_reason_row text, discount_amount_row text, discount_perc_row text, discount_row_total_amount text, discount_total_amount text, discount_with_vat_row text, price_list text, unit_price text, original_price text, price_forcing_reason text, currency_symbol_row text, quantity text, row_taxable_income text, row_total text, row_vat text, tax_rate text, vat_code text, dimension1 text, dimension2 text, dimension3 text, dimension4 text, dimension5 text, dimension_description1 text, dimension_description2 text, dimension_description3 text, dimension_description4 text, dimension_description5 text, dimension_group1 text, dimension_group2 text, dimension_group3 text, dimension_group4 text, dimension_group5 text, dimension_type1 text, dimension_type2 text, dimension_type3 text, dimension_type4 text, dimension_type5 text, hierarchy_description_level1 text, hierarchy_description_level2 text, hierarchy_description_level3 text, hierarchy_description_level4 text, hierarchy_description_level5 text, hierarchy_description_level6 text, hierarchy_description_level7 text, hierarchy_description_level8 text, hierarchy_description_level9 text, hierarchy_description_level10 text, hierarchy_level1 text, hierarchy_level2 text, hierarchy_level3 text, hierarchy_level4 text, hierarchy_level5 text, hierarchy_level6 text, hierarchy_level7 text, hierarchy_level8 text, hierarchy_level9 text, hierarchy_level10 text, attribute_level1 text, attribute_level2 text, attribute_level3 text, attribute_level4 text, attribute_level5 text, attribute_level6 text, attribute_level7 text, attribute_level8 text, attribute_level9 text, attribute_level10 text, attribute_description_level1 text, attribute_description_level2 text, attribute_description_level3 text, attribute_description_level4 text, attribute_description_level5 text, attribute_description_level6 text, attribute_description_level7 text, attribute_description_level8 text, attribute_description_level9 text, attribute_description_level10 text, tailor_cost_row text, tailor_code_row text, tailor_delivery_date_row text, tailor_description_row text, tailor_note text, tailor_product_barcode text, tailor_product_code text, tailor_product_description text, create_date text, last_update text,
                  filename text NOT NULL,
                  import_date timestamptz DEFAULT CURRENT_TIMESTAMP
                )
                """,
                # vendite.pagamenti
                """
                CREATE TABLE IF NOT EXISTS vendite.pagamenti (
                  branch_code text, branch_description text, branch_subtype text, branch_type text, barcode text, document_number text, doc_number_digital text, document_id text, currency_symbol text, currency text, register_code text, printer_serial text, printer_taxation text, printer_z_report text, printer_receipt_number text, year text, document_status text, document_type text, document_type_description text, cause text, cause_description text, note text, document_date text, movement_date text, cancel_date text, confirmation_date_order text, customer_delivery_date text, delivery_date text, delivery_limit_date text, refund_date text, withdrawal_date text, cashback_total_amount text, tax_free_data text, tax_free_number text, discount_reason_description text, discount_reason text, discount_type text, discount_perc text, discount_amount text, promo_discount text, discount_with_vat text, rebates text, total_discount text, tailor_code text, tailor_description text, tailor_delivery_date text, tailor_cost text, taxable_income text, total_amount text, total_quantity text, card_barcode text, client_code text, client_phone_number text, points_balance text, points_earned text, points_previous text, billing_address text, billing_city text, billing_client_code text, billing_company_name text, billing_country text, billing_denomination text, billing_email text, billing_is_company text, billing_name text, billing_pec text, billing_province text, billing_sdi_code text, billing_surname text, billing_vat_code text, billing_zip_code text, sectional text, seller_code text, seller_description text, payment_description text, payment text, channel text, change text, payment_barcode text, payment_code text, payment_desc text, payment_type text, amount text, rounding_amount text, create_date text, last_update text,
                  filename text NOT NULL,
                  import_date timestamptz DEFAULT CURRENT_TIMESTAMP
                )
                """,
                # magazzino.movimenti
                """
                CREATE TABLE IF NOT EXISTS magazzino.movimenti (
                  entity_code text, entity_description text, addressee_type text, addressee text, addressee_description text, addressee_address text, sender_address text, sender text, sender_description text, client_code text, subject_denomination text, branch_code_transfer text, billing_client_code text, billing_denomination text, entity_location text, entity_location_description text, document_barcode text, document_number text, transport_document text, document_id text, document_status text, document_cause text, document_cause_description text, cause_sign text, document_cause_rel text, document_cause_rel_description text, document_type text, document_type_description text, document_type_rel text, document_type_rel_description text, document_number_supplier text, document_delivery_external text, document_date text, total_packages text, movement_date text, movement_datetime text, conversion_rate_company text, conversion_rate_site text, conversion_rate text, discount_total_amount text, company_currency text, site_currency text, currency text, unit_price text, invoice_price text, purchase_price text, row_number text, item_barcode text, item_code text, item_description text, dimension_description1 text, dimension_description2 text, dimension_description3 text, dimension_description4 text, dimension_description5 text, dimension_group1 text, dimension_group2 text, dimension_group3 text, dimension_group4 text, dimension_group5 text, dimension_level1 text, dimension_level2 text, dimension_level3 text, dimension_level4 text, dimension_level5 text, dimension_type1 text, dimension_type2 text, dimension_type3 text, dimension_type4 text, dimension_type5 text, quantity text, quantity_adjusted text, quantity_arrived_store text, quantity_arrived_supplier text, quantity_avilable text, quantity_committed text, quantity_invoiced text, quantity_on_delivery text, quantity_order_purchase text, quantity_order text, quantity_receipted_returned text, quantity_receipted text, quantity_returned text, quantity_stock text, quantity_transfered text, quantity_arrived_warehouse text, quantity_canceled text, quantity_exit text, quantity_order_transfer text, quantity_riassort text, tax_rate text, taxable_value text, vat_code text, vat_code_description text, vat_type_description text, row_total text, row_vat text, average_cost text, total_invoice_amount text, total_purchase_amount text, status text, user_update text, last_update text, create_date text, user_create text, document_external text, doc_number_digital text, note text,
                  filename text NOT NULL,
                  import_date timestamptz DEFAULT CURRENT_TIMESTAMP
                )
                """,
                # magazzino.acquisti
                """
                CREATE TABLE IF NOT EXISTS magazzino.acquisti (
                  document_number text, order_year text, branch_code text, branch_description text, supplier_branch text, supplier_code text, supplier_reference text, buyer_code text, document_status text, confirmation_date_order text, delivery_date text, document_delivery_external text, customer_delivery_date text, delivery_limit_date text, order_date text, note text, discount1 text, discount2 text, discount3 text, discount4 text, discount5 text, currency_symbol text, currency text, row_number text, barcode text, item_type text, item_sub_type text, item_code text, description text, note_row text, season_code text, season_description text, price_purchase_taxable text, price_invoice_taxable text, price_sale text, quantity text, discount1_row text, discount2_row text, discount3_row text, discount4_row text, discount5_row text, dimension1 text, dimension2 text, dimension3 text, dimension4 text, dimension5 text, dimension_description1 text, dimension_description2 text, dimension_description3 text, dimension_description4 text, dimension_description5 text, dimension_group1 text, dimension_group2 text, dimension_group3 text, dimension_group4 text, dimension_group5 text, dimension_type1 text, dimension_type2 text, dimension_type3 text, dimension_type4 text, dimension_type5 text, hierarchy_description_level1 text, hierarchy_description_level2 text, hierarchy_description_level3 text, hierarchy_description_level4 text, hierarchy_description_level5 text, hierarchy_description_level6 text, hierarchy_description_level7 text, hierarchy_description_level8 text, hierarchy_description_level9 text, hierarchy_description_level10 text, hierarchy_level1 text, hierarchy_level2 text, hierarchy_level3 text, hierarchy_level4 text, hierarchy_level5 text, hierarchy_level6 text, hierarchy_level7 text, hierarchy_level8 text, hierarchy_level9 text, hierarchy_level10 text, attribute_level1 text, attribute_level2 text, attribute_level3 text, attribute_level4 text, attribute_level5 text, attribute_level6 text, attribute_level7 text, attribute_level8 text, attribute_level9 text, attribute_level10 text, attribute_description_level1 text, attribute_description_level2 text, attribute_description_level3 text, attribute_description_level4 text, attribute_description_level5 text, attribute_description_level6 text, attribute_description_level7 text, attribute_description_level8 text, attribute_description_level9 text, attribute_description_level10 text, create_date text, last_update text, document_barcode text,
                  filename text NOT NULL,
                  import_date timestamptz DEFAULT CURRENT_TIMESTAMP
                )
                """
            ]
            for sql in tables_sql:
                cursor.execute(sql)

            # Crea/aggiorna la tabella per tracciare i file importati
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS analytics.imported_files (
                    id SERIAL PRIMARY KEY,
                    filename VARCHAR(255) NOT NULL,
                    folder VARCHAR(100) NOT NULL,
                    import_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    file_size BIGINT,
                    records_imported INTEGER
                )
            """)

            # Tenta di rimuovere la vecchia UNIQUE (solo filename) se esiste
            cursor.execute("""
                DO $$
                BEGIN
                    BEGIN
                        ALTER TABLE analytics.imported_files DROP CONSTRAINT imported_files_filename_key;
                    EXCEPTION WHEN undefined_object THEN
                        -- nessun vincolo con quel nome, ignora
                        NULL;
                    END;
                END $$;
            """)

            # Crea una UNIQUE KEY equivalente tramite indice per (filename, folder)
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS ux_imported_files_filename_folder
                ON analytics.imported_files (filename, folder);
            """)

            # Crea gli indici ausiliari (solo per analytics.imported_files(folder))
            indices = [
                "CREATE INDEX IF NOT EXISTS idx_imported_files_folder ON analytics.imported_files(folder)"
            ]
            for idx in indices:
                cursor.execute(idx)
            
            self.db_conn.commit()
            logger.info("Tabelle create/verificate con successo")
            
        except Exception as e:
            self.db_conn.rollback()
            logger.error(f"Errore creazione tabelle: {e}")
            raise

    def get_imported_files(self, folder: str) -> Set[str]:
        """Ottiene l'elenco dei file già importati per una cartella"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute(
                "SELECT filename FROM analytics.imported_files WHERE folder = %s",
                (folder,)
            )
            return {row[0] for row in cursor.fetchall()}
        except Exception as e:
            logger.error(f"Errore lettura file importati: {e}")
            return set()

    def list_ftp_files(self, folder: str) -> List[str]:
        """Lista i file CSV in una cartella FTP specifica"""
        try:
            self.ftp.cwd('/')
            self.ftp.cwd(folder)
            
            files = []
            file_list = self.ftp.nlst()
            
            for filename in file_list:
                if filename.endswith('.csv'):
                    files.append(filename)
            
            logger.info(f"Trovati {len(files)} file CSV in {folder}")
            return sorted(files)
            
        except Exception as e:
            logger.error(f"Errore listing cartella {folder}: {e}")
            return []

    def download_file(self, folder: str, filename: str) -> Optional[str]:
        """Scarica un file dal server FTP in un file temporaneo"""
        try:
            self.ftp.cwd('/')
            self.ftp.cwd(folder)
            
            temp_file = tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.csv')
            
            with temp_file as f:
                self.ftp.retrbinary(f'RETR {filename}', f.write)
            
            logger.info(f"File {filename} scaricato: {temp_file.name}")
            return temp_file.name
            
        except Exception as e:
            logger.error(f"Errore download {filename}: {e}")
            return None

    # DEPRECATED: Non più utilizzato, mantenuto solo per compatibilità/storico.
    def import_csv_as_raw(self, csv_path: str, table_name: str, filename: str, folder: str) -> int:
        """Importa un file CSV come righe di testo raw nella tabella corrispondente usando COPY in batch (DEPRECATED, non utilizzato)"""
        try:
            cursor = self.db_conn.cursor()
            total = 0
            batch = []
            batch_size = int(os.getenv('BATCH_SIZE', '100000'))  # regolabile via env

            def flush_batch():
                nonlocal batch, total
                if not batch:
                    return
                buf = StringIO()
                for fn, line in batch:
                    # separatore tab per non collidere con virgole del CSV
                    buf.write(f"{fn}\t{line}\n")
                buf.seek(0)
                cursor.copy_expert(
                    f"COPY {table_name} (filename, raw_data) FROM STDIN WITH (FORMAT text, DELIMITER E'\\t')",
                    buf
                )
                total += len(batch)
                batch.clear()

            # Lettura streaming, niente readlines() per risparmiare RAM
            with open(csv_path, 'r', encoding='utf-8', errors='replace') as f:
                for line in f:
                    line = line.rstrip('\n')
                    if not line:
                        continue
                    batch.append((filename, line))
                    if len(batch) >= batch_size:
                        flush_batch()
                # flush finale
                flush_batch()

            file_size = os.path.getsize(csv_path)
            # ON CONFLICT sulla coppia (filename, folder); usa unique index creato sopra
            cursor.execute(
                """
                INSERT INTO analytics.imported_files (filename, folder, file_size, records_imported)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (filename, folder) DO UPDATE
                SET import_date = CURRENT_TIMESTAMP,
                    file_size = EXCLUDED.file_size,
                    records_imported = EXCLUDED.records_imported
                """,
                (filename, folder, file_size, total)
            )

            self.db_conn.commit()
            logger.info(f"Importate {total} righe da {filename} in {table_name}")
            return total

        except Exception as e:
            self.db_conn.rollback()
            logger.error(f"Errore importazione {filename} in {table_name}: {e}")
            raise

    import csv

    def import_csv_to_text_columns(self, csv_path: str, table_name: str, filename: str, folder: str) -> int:
        try:
            cols = self.table_columns[table_name]
            cursor = self.db_conn.cursor()
            total = 0
            batch_size = int(os.getenv('BATCH_SIZE', '100000'))

            def flush(rows: list):
                if not rows:
                    return 0
                buf = StringIO()
                writer = csv.writer(buf)
                writer.writerows(rows)
                buf.seek(0)
                cursor.copy_expert(
                    f"COPY {table_name} (filename, {', '.join(cols)}) FROM STDIN WITH (FORMAT csv)",
                    buf
                )
                return len(rows)

            rows_batch = []
            with open(csv_path, 'r', encoding='utf-8', errors='replace', newline='') as f:
                reader = csv.DictReader(f)
                for r in reader:
                    # supporta header maiuscolo/minuscolo
                    out = [filename]
                    for c in cols:
                        v = r.get(c.upper())
                        if v is None:
                            v = r.get(c)
                        if v is None:
                            v = ''
                        out.append(v)
                    rows_batch.append(out)
                    if len(rows_batch) >= batch_size:
                        total += flush(rows_batch)
                        rows_batch.clear()
                # flush finale
                total += flush(rows_batch)
                rows_batch.clear()

            file_size = os.path.getsize(csv_path)
            cursor.execute(
                """
                INSERT INTO analytics.imported_files (filename, folder, file_size, records_imported)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (filename, folder) DO UPDATE
                SET import_date = CURRENT_TIMESTAMP,
                    file_size = EXCLUDED.file_size,
                    records_imported = EXCLUDED.records_imported
                """,
                (filename, folder, file_size, total)
            )
            self.db_conn.commit()
            logger.info(f"Importate {total} righe da {filename} in {table_name}")
            return total

        except Exception as e:
            self.db_conn.rollback()
            logger.error(f"Errore importazione {filename} in {table_name}: {e}")
            raise

    def process_folder(self, folder: str) -> None:
        """Processa tutti i file nuovi in una cartella FTP"""
        logger.info(f"Processando cartella: {folder}")
        
        # Ottieni i file già importati
        imported_files = self.get_imported_files(folder)
        
        # Lista i file disponibili sul server FTP
        available_files = self.list_ftp_files(folder)
        
        # Filtra i file non ancora importati
        new_files = [f for f in available_files if f not in imported_files]
        
        if not new_files:
            logger.info(f"Nessun file nuovo in {folder}")
            return
        
        logger.info(f"File nuovi da importare in {folder}: {len(new_files)}")
        
        table_name = self.folder_mapping.get(folder)
        if not table_name:
            logger.warning(f"Cartella {folder} non mappata, salto.")
            return
        
        for filename in new_files:
            try:
                # Scarica il file
                temp_path = self.download_file(folder, filename)
                if not temp_path:
                    continue
                
                # Importa il file come raw data
                records_imported = self.import_csv_to_text_columns(temp_path, table_name, filename, folder)
                
                # Pulisci il file temporaneo
                os.unlink(temp_path)
                
                logger.info(f"Completato: {filename} ({records_imported} righe)")
                
            except Exception as e:
                logger.error(f"Errore processando {filename}: {e}")
                continue

    def run(self) -> None:
        """Esegue il processo completo di sincronizzazione"""
        try:
            logger.info("=" * 50)
            logger.info("Avvio connettore FTP")
            logger.info("=" * 50)
            
            # Connessioni
            self.connect_ftp()
            self.connect_db()
            
            # Crea tutte le tabelle necessarie
            self.create_tables()
            logger.info("Config letta da env: FTP_TLS=%s, BATCH_SIZE=%s" % (self.ftp_config.get('use_tls'), os.getenv('BATCH_SIZE', '100000')))
            
            # Processa ogni cartella
            for folder in self.folder_mapping.keys():
                try:
                    self.process_folder(folder)
                except Exception as e:
                    logger.error(f"Errore processando cartella {folder}: {e}")
                    continue
            
            logger.info("=" * 50)
            logger.info("Sincronizzazione completata con successo")
            logger.info("=" * 50)
            
        except Exception as e:
            logger.error(f"Errore generale: {e}")
            raise
        finally:
            # Chiudi connessioni
            if self.ftp:
                try:
                    self.ftp.quit()
                except:
                    pass
            if self.db_conn:
                self.db_conn.close()

@functions_framework.http
def sync(requests):
    """HTTP Function entrypoint (come nel tuo script che funziona)"""
    connector = FTPConnector()
    try:
        connector.run()
        return jsonify({"status": "ok", "message": "Sincronizzazione completata!"}), 200
    except Exception as e:
        logging.exception("Errore durante la sincronizzazione")
        return jsonify({"status": "error", "message": str(e)}), 500