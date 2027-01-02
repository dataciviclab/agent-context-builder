# Session Bootstrap

**Generated**: 2027-01-02T13:08:10.531658
**Artifacts**: topic_index v8 · triage v2 · bootstrap v1

## Stato

Radar: 65 fonti GREEN 58 · RED 3 · Registry: 44 repo · 568 dataset

## Richiede attenzione

- [PR] appalti-pubblici#20: feat(anac-smartcig): intake affidamenti diretti sotto soglia (#2)
- [PR] appalti-pubblici#19: feat(anac-cross): codice IPA della stazione appaltante (#13)
- [PR] bilancio-pubblico#63: fix(bdap-entrate-stato): separa Titolo I e II in mart_trend_tributarie
- [PR] data-explorer#427: feat(sito): Osservatori, Visualizzazioni e homepage con i dati reali
- [PR] data-explorer#416: fix(gcs): migra data-explorer a lab-connectors 0.22 (P7)
- [PR] 2 dependabot bump (skipped)
- [Fonte] aci: missing_data → verify used items
- [Fonte] adm_opendata: inventory change → review inventory changes
- [Fonte] agcm: inventory change → review inventory changes
- [Pipeline] appalti-pubblici/anac_fonti_finanziamento: warn — mart senza required_columns/primary_key: mart_fonti
- [Pipeline] appalti-pubblici/anac_fonti_finanziamento: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] appalti-pubblici/anac_partecipanti: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] costituzione-italiana/sentenze_complete: warn — mart senza required_columns/primary_key: mart_sentenze_complete_sintesi
- [Pipeline] inpa-reclutamento/inpa_bandi_open: warn — mart senza required_columns/primary_key: mart_ultimo_aggiornamento
- [Pipeline] inpa-reclutamento/inpa_comunicazioni: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] inpa-reclutamento/inpa_insight: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] open-aci/aci_parco_comune: warn — notes.md assente
- [Pipeline] open-aci/aci_parco_comune_classe_euro: warn — notes.md assente
- [Pipeline] open-aci/aci_parco_provincia_eta: warn — notes.md assente
- [Pipeline] open-aci/aci_parco_provincia_soggetto: warn — notes.md assente
- [Pipeline] open-aci/aci_parco_regione_alimentazione: warn — notes.md assente
- [Pipeline] open-mim/mim_alunni_corso_eta: warn — dataset.description assente
- [Pipeline] open-mim/mim_anagrafica_scuole_statali: warn — dataset.description assente
- [Pipeline] open-mim/mim_docenti_supplenti: warn — dataset.description assente
- [Pipeline] open-mim/mim_docenti_titolari: warn — dataset.description assente
- [Pipeline] open-mim/mim_personale_ata: warn — dataset.description assente
- [Pipeline] open-mim/mim_personale_ata_supplenti: warn — dataset.description assente
- [Pipeline] open-mim/mim_scuola_infanzia: warn — dataset.description assente
- [Pipeline] open-noipa/noipa_amministrati: warn — category 'pubblica-amministrazione' fuori dal vocabolario
- [Pipeline] open-noipa/noipa_assenze: warn — category 'pubblica-amministrazione' fuori dal vocabolario
- [Pipeline] open-noipa/noipa_contratti: warn — category 'pubblica-amministrazione' fuori dal vocabolario
- [Pipeline] open-noipa/noipa_pendolarismo: warn — category 'pubblica-amministrazione' fuori dal vocabolario
- [Pipeline] open-noipa/noipa_ritenute_fiscali: warn — category 'pubblica-amministrazione' fuori dal vocabolario
- [Pipeline] open-noipa/noipa_ritenute_previdenziali: warn — category 'pubblica-amministrazione' fuori dal vocabolario
- [Pipeline] open-noipa/noipa_amministrati: warn — notes.md assente
- [Pipeline] open-noipa/noipa_assenze: warn — notes.md assente
- [Pipeline] open-noipa/noipa_contratti: warn — notes.md assente
- [Pipeline] open-noipa/noipa_pendolarismo: warn — notes.md assente
- [Pipeline] open-noipa/noipa_ritenute_fiscali: warn — notes.md assente
- [Pipeline] open-noipa/noipa_ritenute_previdenziali: warn — notes.md assente
- [Pipeline] open-noipa/noipa_contratti: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] open-noipa/noipa_pendolarismo: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] open-pnrr/pinqua: warn — mart senza required_columns/primary_key: mart_pinqua_catena
- [Pipeline] open-pnrr/pnrr_gare: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] open-pnrr/pnrr_pagamenti: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] open-pnrr/pnrr_progetti: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] open-pnrr/pnrr_quadro_finanziario: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] open-pnrr/pnrr_tag_clima_digitale: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] open-politica/camera_atti_dibattito: warn — clean.required_columns o clean.validate.not_null assenti
- [Pipeline] open-politica/camera_firmatari: warn — clean.required_columns o clean.validate.not_null assenti
- [Pipeline] open-politica/osservatorio_parlamento: warn — clean.required_columns o clean.validate.not_null assenti
- [Pipeline] open-politica/senato_relatori: warn — clean.required_columns o clean.validate.not_null assenti
- [Pipeline] open-politica/senato_votazioni_oggetto: warn — clean.required_columns o clean.validate.not_null assenti
- [Pipeline] open-politica/camera_atti_dibattito: warn — dataset.description assente
- [Pipeline] open-politica/camera_commissioni: warn — dataset.description assente
- [Pipeline] open-politica/camera_ddl: warn — dataset.description assente
- [Pipeline] open-politica/camera_deputati_legislature: warn — dataset.description assente
- [Pipeline] open-politica/camera_firmatari: warn — dataset.description assente
- [Pipeline] open-politica/camera_gruppi: warn — dataset.description assente
- [Pipeline] open-politica/camera_incarichi: warn — dataset.description assente
- [Pipeline] open-politica/camera_interventi: warn — dataset.description assente
- [Pipeline] open-politica/camera_iter: warn — dataset.description assente
- [Pipeline] open-politica/camera_leggi: warn — dataset.description assente
- [Pipeline] open-politica/camera_relatori: warn — dataset.description assente
- [Pipeline] open-politica/camera_sindisp: warn — dataset.description assente
- [Pipeline] open-politica/camera_sindisp_destinatari: warn — dataset.description assente
- [Pipeline] open-politica/camera_sindisp_firmatari: warn — dataset.description assente
- [Pipeline] open-politica/camera_votazioni_sparql: warn — dataset.description assente
- [Pipeline] open-politica/camera_voti: warn — dataset.description assente
- [Pipeline] open-politica/membri_governo: warn — dataset.description assente
- [Pipeline] open-politica/osservatorio_parlamento: warn — dataset.description assente
- [Pipeline] open-politica/ponte_persona: warn — dataset.description assente
- [Pipeline] open-politica/ponti_parlamento: warn — dataset.description assente
- [Pipeline] open-politica/senato_anagrafica: warn — dataset.description assente
- [Pipeline] open-politica/senato_commissioni: warn — dataset.description assente
- [Pipeline] open-politica/senato_corpus_parlamento: warn — dataset.description assente
- [Pipeline] open-politica/senato_ddl: warn — dataset.description assente
- [Pipeline] open-politica/senato_emendamenti_lod: warn — dataset.description assente
- [Pipeline] open-politica/senato_firmatari: warn — dataset.description assente
- [Pipeline] open-politica/senato_gruppi: warn — dataset.description assente
- [Pipeline] open-politica/senato_interventi: warn — dataset.description assente
- [Pipeline] open-politica/senato_relatori: warn — dataset.description assente
- [Pipeline] open-politica/senato_sindisp: warn — dataset.description assente
- [Pipeline] open-politica/senato_votazioni: warn — dataset.description assente
- [Pipeline] open-politica/senato_votazioni_oggetto: warn — dataset.description assente
- [Pipeline] open-politica/voti_ddl_dettaglio: warn — dataset.description assente
- [Pipeline] open-politica/camera_commissioni: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] open-politica/camera_ddl: warn — mart senza required_columns/primary_key: mart_stato, mart_firmatari
- [Pipeline] open-politica/camera_firmatari: warn — mart senza required_columns/primary_key: mart_firmatari_per_deputato
- [Pipeline] open-politica/camera_leggi: warn — mart senza required_columns/primary_key: mart_normattiva, mart_costituzionali
- [Pipeline] open-politica/camera_sindisp: warn — mart senza required_columns/primary_key: mart_anni
- [Pipeline] open-politica/camera_sindisp_destinatari: warn — mart senza required_columns/primary_key: mart_per_ministro
- [Pipeline] open-politica/camera_sindisp_firmatari: warn — mart senza required_columns/primary_key: mart_per_deputato
- [Pipeline] open-politica/osservatorio_parlamento: warn — mart senza required_columns/primary_key: mart_kpi
- [Pipeline] open-politica/ponti_parlamento: warn — mart senza required_columns/primary_key: mart_ponti_sintesi
- [Pipeline] open-politica/senato_commissioni: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] open-politica/senato_corpus_parlamento: warn — mart senza required_columns/primary_key: mart_decreti_peso, mart_intensita_emendativa
- [Pipeline] open-politica/senato_emendamenti_lod: warn — mart senza required_columns/primary_key: mart_per_atto
- [Pipeline] open-politica/senato_gruppi: warn — mart senza required_columns/primary_key: mart_gruppi_attuali, mart_carica_gruppo
- [Pipeline] open-politica/senato_relatori: warn — mart senza required_columns/primary_key: mart_relatori_per_senatore
- [Pipeline] open-politica/senato_sindisp: warn — notes.md assente
- [Pipeline] open-politica/camera_deputati_legislature: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] open-politica/membri_governo: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] open-politica/osservatorio_parlamento: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] open-politica/ponti_parlamento: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] open-politica/senato_corpus_parlamento: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] patrimonio-territorio/mef_patrimonio_detenzioni: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] patrimonio-territorio/mef_patrimonio_immobili: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] terzo-settore/ets_anac: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] terzo-settore/ets_fts: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] terzo-settore/ets_mef: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] terzo-settore/ets_pnrr: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] terzo-settore/ets_rna: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] terzo-settore/ets_unified: warn — clean.validate.primary_key assente: nessun controllo duplicati

## Analisi pubbliche (45)

Ultime pagine Explorer: anac-bandi-gara, attivita-aula, bdap-lea
