🎥 Bot de Vídeo Automático (Telegram + IA)

Um bot de Telegram "Full Stack" que atua como uma fábrica de vídeos autônomo. Ele recebe um tema via chat, gera o roteiro usando Google Gemini, cria a narração com Vozes Neurais (Edge-TTS), gera imagens via Flux (Pollinations.ai) e renderiza o vídeo final usando MoviePy.

Ideal para criação de conteúdo rápido para TikTok, Reels e YouTube Shorts (formato 9:16).

🚀 Funcionalidades

Cérebro (Roteiro): Integração com Gemini 2.0 Flash para criar roteiros virais e prompts de imagem em inglês.

Voz (TTS): Utiliza vozes neurais brasileiras (Antonio, Francisca, etc.) via edge-tts (sem custos de API).

Visual (Imagens): Geração de imagens via API da Pollinations (Modelo Flux), sem necessidade de chave de API.

Renderização Híbrida: Compatível tanto com MoviePy v1.x quanto com a nova v2.x.

Efeitos: Aplicação automática de "Zoom In" (Efeito Ken Burns) nas imagens estáticas.

🛠️ Pré-requisitos

Python 3.10+ instalado.

Uma conta no Telegram (para criar o bot).

Uma chave de API do Google AI Studio (Gemini).

Bibliotecas Necessárias

Instale todas as dependências com o comando abaixo:

pip install python-telegram-bot google-generativeai edge-tts moviepy requests pillow


Nota sobre o MoviePy: Este script possui um sistema de importação híbrido. Ele funciona tanto com a versão estável antiga (1.0.3) quanto com a nova versão (2.0+). Se tiver problemas de renderização, tente: pip install moviepy==1.0.3.

⚙️ Configuração

Antes de rodar, você precisa editar as variáveis de segurança no início do código:

Abra o arquivo do script (ex: bot_video.py).

Localize a seção ÁREA DE SEGURANÇA:

# --- ÁREA DE SEGURANÇA: SUAS CHAVES AQUI ---
TELEGRAM_TOKEN = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11" # Seu Token do BotFather
GEMINI_API_KEY = "AIzaSy..." # Sua chave do Google AI Studio


Como obter as chaves:

Telegram Token: Abra o @BotFather no Telegram, envie /newbot e siga as instruções.

Gemini API Key: Acesse o Google AI Studio e gere uma chave gratuita.

▶️ Como Usar

Execute o script no seu terminal:

python bot_video.py


Abra o seu bot no Telegram e clique em Iniciar (ou envie /start).

O bot responderá: 🎥 Fábrica Pronta! Envie o tema.

Digite qualquer tema. Exemplo:

"Curiosidades sobre o Buraco Negro"

"História de terror curta em uma floresta"

"3 Dicas de Produtividade"

Aguarde o processo (o bot envia atualizações de status: Roteiro > Áudio > Imagens > Render).

Receba o vídeo .mp4 pronto diretamente no chat!

📂 Estrutura do Processo

Quando você envia um tema, o script realiza as seguintes etapas internamente:

Geração de Texto: O Gemini cria um JSON contendo o roteiro falado e 5 prompts visuais descritivos em inglês.

Audio: O texto é convertido para MP3 usando o edge-tts (velocidade +8%).

Imagens: O script baixa 5 imagens baseadas nos prompts gerados.

Renderização:

Calcula o tempo de exibição de cada imagem com base na duração do áudio.

Aplica um efeito de zoom suave.

Concatena tudo e sincroniza o áudio.

Limpeza: Envia o vídeo e apaga a pasta temporária criada.

⚠️ Solução de Problemas Comuns

Erro AttributeError: module 'PIL.Image' has no attribute 'ANTIALIAS':

O script já possui uma correção automática para isso nas primeiras linhas. Certifique-se de que o bloco if not hasattr(PIL.Image, 'ANTIALIAS'): está presente.

Erro de ffmpeg não encontrado:

O moviepy geralmente baixa o ffmpeg automaticamente. Se der erro, certifique-se de ter o FFmpeg instalado no sistema ou use pip install imageio-ffmpeg.

Vídeo sem som ou tela preta:

Isso geralmente ocorre por codecs ausentes no player de vídeo do seu PC. Tente abrir com o VLC ou envie para o celular para testar.

⚖️ Licença e Aviso

Este é um projeto educacional.

Respeite os termos de serviço do Google AI (Gemini).

As imagens geradas pela Pollinations.ai são públicas.

Não utilize para gerar conteúdo ofensivo ou spam.