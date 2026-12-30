/* Configuração PÚBLICA da medição de audiência.
   Enquanto "ga4" estiver vazio, nenhum rastreador é carregado, mesmo com consentimento.
   Na ativação, cole aqui o ID de medição do Google Analytics 4 (formato G-XXXXXXXXXX).
   Esse ID é público por natureza. NUNCA coloque aqui senhas, chaves de API ou tokens. */
window.AUDIENCIA_CONFIG = {
  ga4: '',
  /* muda quando as categorias de cookies mudarem: quem já escolheu é perguntado de novo */
  versao: '2026-12-30',
  /* a escolha vale por 12 meses; depois o aviso volta uma vez */
  validadeDias: 365
};
