# Session Bootstrap

**Generated**: 2027-01-01T05:39:57.862277
**Artifacts**: topic_index v8 · triage v2 · bootstrap v1

## Stato

Radar: 65 fonti GREEN 59 · RED 1 · Registry: 44 repo · 568 dataset

## Richiede attenzione

- [PR] appalti-pubblici#20: feat(anac-smartcig): intake affidamenti diretti sotto soglia (#2)
- [PR] appalti-pubblici#19: feat(anac-cross): codice IPA della stazione appaltante (#13)
- [PR] bilancio-pubblico#63: fix(bdap-entrate-stato): separa Titolo I e II in mart_trend_tributarie
- [PR] data-explorer#416: fix(gcs): migra data-explorer a lab-connectors 0.22 (P7)
- [PR] data-explorer#412: feat(clean): URL firmati e registry-first per loader CLEAN
- [PR] 6 dependabot bump (skipped)
- [Fonte] aci: missing_data → verify used items
- [Fonte] adm_opendata: inventory change → review inventory changes
- [Fonte] agcm: inventory change → review inventory changes
- [Pipeline] appalti-pubblici/anac_aggiudicatari: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_aggiudicazioni: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_avvio_contratto: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_bandi_gara: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_collaudo: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_cup: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_fine_contratto: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_partecipanti: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_sospensioni: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_stati_avanzamento: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_subappalti: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_varianti: warn — dataset.description assente
- [Pipeline] appalti-pubblici/anac_aggiudicatari: warn — mart senza required_columns/primary_key: mart_top_aggiudicatari
- [Pipeline] appalti-pubblici/anac_aggiudicazioni: warn — mart senza required_columns/primary_key: mart_annuale, mart_dettaglio
- [Pipeline] appalti-pubblici/anac_avvio_contratto: warn — mart senza required_columns/primary_key: mart_avvio_contratto
- [Pipeline] appalti-pubblici/anac_bandi_gara: warn — mart senza required_columns/primary_key: mart_annuale, mart_trend_pnrr, mart_top_stazioni, mart_esiti_per_procedura, mart_trend_settore, mart_sa_profilo, mart_cig
- [Pipeline] appalti-pubblici/anac_collaudo: warn — mart senza required_columns/primary_key: mart_collaudo
- [Pipeline] appalti-pubblici/anac_cross: warn — mart senza required_columns/primary_key: mart_panoramica, mart_imprese, mart_ritardi_per_sa, mart_competitivita, mart_esecuzione, mart_ritardi_contratto, mart_collaudo_ritardo, mart_sforamento, mart_chi_paga
- [Pipeline] appalti-pubblici/anac_cup: warn — mart senza required_columns/primary_key: mart_cup
- [Pipeline] appalti-pubblici/anac_fine_contratto: warn — mart senza required_columns/primary_key: mart_fine_contratto, mart_motivi_fine
- [Pipeline] appalti-pubblici/anac_fonti_finanziamento: warn — mart senza required_columns/primary_key: mart_fonti
- [Pipeline] appalti-pubblici/anac_partecipanti: warn — mart senza required_columns/primary_key: mart_top_partecipanti
- [Pipeline] appalti-pubblici/anac_quadro_economico: warn — mart senza required_columns/primary_key: mart_cig, mart_eventi
- [Pipeline] appalti-pubblici/anac_sospensioni: warn — mart senza required_columns/primary_key: mart_sospensioni
- [Pipeline] appalti-pubblici/anac_stati_avanzamento: warn — mart senza required_columns/primary_key: mart_sal, mart_cig_sal
- [Pipeline] appalti-pubblici/anac_stazioni_appaltanti: warn — mart senza required_columns/primary_key: mart_natura, mart_territorio
- [Pipeline] appalti-pubblici/anac_subappalti: warn — mart senza required_columns/primary_key: mart_top_subappalti
- [Pipeline] appalti-pubblici/anac_varianti: warn — mart senza required_columns/primary_key: mart_varianti
- [Pipeline] appalti-pubblici/anac_cross: warn — notes.md assente
- [Pipeline] appalti-pubblici/anac_fonti_finanziamento: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] appalti-pubblici/anac_partecipanti: warn — clean.validate.primary_key assente: nessun controllo duplicati
- [Pipeline] inpa-reclutamento/inpa_comunicazioni: warn — mart senza required_columns/primary_key: mart_sintesi
- [Pipeline] inpa-reclutamento/inpa_insight: warn — mart senza required_columns/primary_key: mart_sintesi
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
