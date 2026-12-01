# Atlas Molecular v2.0
[Catálogo público](https://mesquita1991.github.io/atlas-molecular/) · [Fontes](https://mesquita1991.github.io/atlas-molecular/fontes.html)

Preserva integralmente o Atlas v1.0 em docs/v1.html; index.html acrescenta navegação à v2.0. Os dados iniciais provêm da v1.0, não representam coleta remota confirmada. As estruturas são computacionais (RDKit), não IA generativa. A página de fontes mostra separadamente cada propriedade externa e proveniência.

## Atualização
GitHub Actions: push publica; cron diário 07:17 UTC e workflow_dispatch coletam, validam, versionam e publicam. IUPHAR exige uma chave obtida com o provedor; cadastrar como Actions secret GTP_API_KEY, nunca no frontend. PubChem, ChEBI via OLS4 e ChEMBL sem credencial no código. Correspondência pelo InChIKey inteiro. Erros preservam último registro confirmado; resultados ausentes não indicam ausência biológica. A coleta ChEMBL é limitada aos primeiros 25 registros por molécula.

## Expansão
Adicionar registros a docs/data/seed.json e atualizar a representação 2D/3D da v1 separadamente; executar scripts/collect.py e scripts/validate.py. A v2 de fontes aceita novos registros sem modificar seu HTML. A matriz Tanimoto histórica não se expande automaticamente.

## Integração futura
GET data/snapshot.json, versão 2.0, chave InChIKey; esquema em data/schema.json. Nenhuma alteração direta no InteraCann.

## Fontes e uso
PubChem https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest ; ChEBI/OLS https://www.ebi.ac.uk/ols4 ; ChEMBL https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services ; IUPHAR/BPS https://www.guidetopharmacology.org/webServices.jsp . Respeitar atribuição e licenças originais (IUPHAR ODbL e CC BY-SA 4.0). O catálogo não constitui validação clínica de interações. 
