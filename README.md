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

## Rede farmacológica v3.0
`docs/rede.html` usa `data/pharmacology-network.json` gerado em cada build pelo script `scripts/build_network.py`, a partir do snapshot e `data/pharmacology-curated.json`. Mecanismos curatoriais e medidas ChEMBL são camadas distintas. pX somente para Ki/Kd/IC50/EC50 exatos, positivos e sem comentário de validade; não há pontuação clínica. A ausência de exposição livre ou eficácia intrínseca é explícita. O catálogo histórico permanece intacto. O cron original diário permanece inalterado.

## Exposição e tempo v4.0
`docs/pkpd.html` contém cenários independentes de decaimento terminal ou séries de concentração interpoladas. C livre = fu × C total. A razão C livre/X não é ocupação. Kd e Hill são hipóteses separadas, com parâmetros explícitos. `docs/data/pkpd-profiles.json` registra fontes por parâmetro; não há C0/Emax preenchidos automaticamente. Metabólitos não herdam parâmetros. Metadados de ensaio ChEMBL são gerados em lotes durante o build, com ausência explícita. Testes Node e smoke test de carregamento em navegador no workflow existente; cron inalterado.

## Laboratório mecanístico v5.0
`docs/mechanistic.html`: duas entidades parentais e dois metabólitos fictícios, administração repetida, distribuição central/periférica, metabolismo saturável com competição opcional, compartimento de efeito, ocupação competitiva de sítio único e resposta relativa idealizada. Não calibrado para medicamentos reais. Sensibilidade reproduzível por semente, balanço molar, testes Node e navegador obrigatórios antes do deploy. Não substitui dados clínicos, Emax, ou autenticação IUPHAR. Agendamento diário inalterado.

## Calibração empírica v6.0
`docs/calibration.html`: modelo oral reduzido, mínimos quadrados não ponderados, ajuste condicionado a ka>ke e basal medido, perfil de SSE, comparação externa sem reajuste e exportação local. Piloto humano cafeína: Kakuda2014 (ajuste), Tanaka2014 (teste); transferência insatisfatória. Publicado apenas resumo derivado, pois arquivos FAIRDOM não declaram licença de reuso. Nenhum parâmetro do motor mecanístico v5 foi recalibrado. Dados originais podem ser importados localmente com autorização. Testes matemáticos e navegador obrigatórios; cron diário preservado.

## PK populacional v7.0
Módulo independente `docs/population.html` e motor JS. LOSO por DOI normalizado, dados individuais pareados de precursor/metabólito, efeitos aleatórios gaussianos de escala de publicação e indivíduo integrados analiticamente, resíduo lognormal por analito. Dois modelos estruturais avaliados nos mesmos folds, predição marginal mediana sem ajuste externo. Benchmark exclusivamente sintético; nenhum dado humano individual pareado validado ou importado nesta versão. Dados locais autorizados podem ser importados conforme esquema; sem BLQ/crossover/basal positivo. Métricas por analito, por publicação e por tempo; cobertura condicional sem incerteza de parâmetros. Cron diário inalterado. Nenhuma atualização do simulador mecanístico v5 com parâmetros fictícios.
