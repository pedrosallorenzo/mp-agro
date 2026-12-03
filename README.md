# Objetivo do projeto

Aprender e construir pela primeira vez um projeto envolvendo Dados, Ops e ML

# Sobre o que é o projeto?

O tema gira em torno de uma cooperativa no ramo do agronegócio e que quer estimar a produtividade da safra por fazendo durante a temporada, combinando histórico de produção e clima, e alertar sobre riscos de seca.

# Fontes de dados

- Sistema da cooperativa: cadastro de fazendas e talhões, plantios (cultura, área e data) e colheitas das últimas 5 safras

- Clima: API Open-Meteo, consultada pela localização de cada fazenda (chuva, temperatura e umidade do solo, com histórico e previsão).

# Requisitos

- Ingestão diária do clima, pronta ATÉ 6h (SLA);
- Previsão de produtividade por talhão, atualizada semanalmente durante a sagra;
- Alerta de risco de seca por região;
- Histórico completo das safras;
- Testes de qualidade dedados;
- AWS;
- LGPD.

# Fora do escopo

- Imagens de satélite;
- Tempo real;
- App pros agrônomos,

# Infraestrutura (Cloud)

Utilizaremos a AWS como provedora de serviços de Cloud;
As configurações são: - Região: us-east-1 - Users: IAM User (Admin)
