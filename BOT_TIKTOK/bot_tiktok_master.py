import os
import asyncio
import json
import logging
import re
import time
import requests
import shutil
import traceback
import PIL.Image 

# --- CORREÇÃO PARA BIBLIOTECAS ANTIGAS (PILLOW) ---
if not hasattr(PIL.Image, 'ANTIALIAS'):
    PIL.Image.ANTIALIAS = PIL.Image.LANCZOS

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, CallbackQueryHandler, filters
import google.generativeai as genai
import edge_tts

# --- IMPORTAÇÃO HÍBRIDA DO MOVIEPY (V1 e V2) ---
MOVIEPY_VERSION = 1
try:
    # Tenta importar como na versão 1.0.3 (Antiga)
    from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips
    print("✅ Motor de Vídeo: Versão Clássica (1.x) detectada.")
except ImportError:
    try:
        # Tenta importar como na versão 2.0+ (Nova)
        from moviepy import AudioFileClip, ImageClip, concatenate_videoclips
        MOVIEPY_VERSION = 2
        print("✅ Motor de Vídeo: Versão Moderna (2.x) detectada.")
    except ImportError:
        print("❌ ERRO CRÍTICO: MoviePy não encontrado.")
        print("Rode: py -m pip install moviepy")
        exit()

# --- ÁREA DE SEGURANÇA: SUAS CHAVES AQUI ---
TELEGRAM_TOKEN = "token_do_seu_bot_aqui"
GEMINI_API_KEY = "API key_da_Google_aqui"

# Configuração de Logs
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.0-flash')

# --- VOZES ---
VOZES_DISPONIVEIS = {
    "Antonio": "pt-BR-AntonioNeural",
    "Francisca": "pt-BR-FranciscaNeural",
    "Donato": "pt-BR-DonatoNeural",
    "Brenda": "pt-BR-BrendaNeural"
}

# --- CÉREBRO ---
SYSTEM_PROMPT_BASE = """
Você é um Editor de Vídeo Automático.
META: Criar um roteiro visualmente rico para TikTok.

REGRAS:
1. Gere EXATAMENTE 5 prompts de imagem em Inglês.
2. Roteiro de 150 a 200 palavras.
3. Saída APENAS JSON.

ESTRUTURA JSON:
{
    "titulo": "Titulo Viral",
    "sugestao_voz": "Antonio",
    "roteiro_falado": "Texto limpo.",
    "roteiro_visual": "Guia visual.",
    "hashtags_virais": "#Tag1 #Tag2",
    "prompts_midia": ["Prompt 1", "Prompt 2", "Prompt 3", "Prompt 4", "Prompt 5"]
}
"""

def limpar_json(texto_sujo):
    try:
        match = re.search(r"\{.*\}", texto_sujo, re.DOTALL)
        if match: return json.loads(match.group(0), strict=False)
        return None
    except: return None

def baixar_imagem_ia(prompt, index, pasta_temp):
    """Baixa imagem da API Pollinations"""
    prompt_clean = prompt.replace("--ar 9:16", "").strip()
    url = f"https://pollinations.ai/p/{requests.utils.quote(prompt_clean)}?width=720&height=1280&model=flux"
    nome_arquivo = f"{pasta_temp}/img_{index}.jpg"
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            with open(nome_arquivo, 'wb') as f: f.write(response.content)
            return nome_arquivo
    except: pass
    return None

def aplicar_zoom(clip, duracao):
    """Aplica zoom compatível com V1 e V2"""
    if MOVIEPY_VERSION == 1:
        # Sintaxe V1: resize com lambda
        return clip.resize(lambda t : 1 + 0.04*t).set_position(('center', 'center'))
    else:
        # Sintaxe V2: resized (se disponível) ou transform
        # Tenta usar o método mais comum da v2, ou retorna estático se falhar para não crashar
        try:
            # Na v2, muitas vezes usa-se effects.vfx.Resize. 
            # Como fallback seguro para v2 simples: Retorna estático centralizado.
            # Se quiser zoom na v2, precisaria importar vfx explicitamente.
            # Para estabilidade agora, vamos manter estático na v2 ou usar with_position
            return clip.with_position("center")
        except:
            return clip

def renderizar_video_completo_sync(audio_path, imagens_paths, output_path):
    """Renderiza o vídeo"""
    try:
        logging.info("🎬 Iniciando render...")
        
        if not os.path.exists(audio_path) or not imagens_paths: return False, "Arquivos faltando"

        audio_clip = AudioFileClip(audio_path)
        duracao_total = audio_clip.duration + 0.5
        tempo_por_imagem = duracao_total / len(imagens_paths)
        
        clips = []
        for img_path in imagens_paths:
            if not os.path.exists(img_path): continue
            
            if MOVIEPY_VERSION == 2:
                 img_clip = ImageClip(img_path).with_duration(tempo_por_imagem)
            else:
                 img_clip = ImageClip(img_path).set_duration(tempo_por_imagem)

            # Aplica efeito compatível
            img_clip = aplicar_zoom(img_clip, tempo_por_imagem)
            clips.append(img_clip)
            
        if not clips: return False, "Sem imagens válidas"

        final_video = concatenate_videoclips(clips, method="compose")
        
        if MOVIEPY_VERSION == 2:
             final_video = final_video.with_audio(audio_clip).with_fps(24)
        else:
             final_video = final_video.set_audio(audio_clip).set_fps(24)
        
        final_video.write_videofile(output_path, codec="libx264", audio_codec="aac", preset="ultrafast", threads=4, logger=None)
        return True, "Sucesso"
        
    except Exception as e:
        return False, str(traceback.format_exc())

async def gerar_audio(texto, voz, caminho):
    try:
        communicate = edge_tts.Communicate(texto, voz, rate="+8%")
        await communicate.save(caminho)
        return True
    except: return False

# --- FLUXO ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🎥 **Fábrica Pronta!** Envie o tema.")

async def receber_tema(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tema = update.message.text
    chat_id = update.message.chat_id
    msg = await update.message.reply_text("🧠 Criando Roteiro...")

    # 1. Roteiro
    try:
        response = model.generate_content(f"{SYSTEM_PROMPT_BASE}\nTEMA: {tema}")
        dados = limpar_json(response.text)
        if not dados: raise Exception("JSON Inválido")
    except Exception as e:
        await context.bot.edit_message_text(chat_id, msg.message_id, text=f"❌ Erro IA: {e}")
        return

    id_proj = str(int(time.time()))
    os.makedirs(id_proj, exist_ok=True)

    # 2. Áudio
    await context.bot.edit_message_text(chat_id, msg.message_id, text="🎙️ Gerando Áudio...")
    voz = VOZES_DISPONIVEIS.get(dados.get('sugestao_voz', 'Antonio'), "pt-BR-AntonioNeural")
    audio_path = f"{id_proj}/audio.mp3"
    
    if not await gerar_audio(dados['roteiro_falado'], voz, audio_path):
        await context.bot.send_message(chat_id, "❌ Erro áudio.")
        return

    # 3. Imagens
    await context.bot.edit_message_text(chat_id, msg.message_id, text="🎨 Baixando Imagens...")
    imagens = []
    tasks = [asyncio.to_thread(baixar_imagem_ia, p, i, id_proj) for i, p in enumerate(dados.get('prompts_midia', []))]
    results = await asyncio.gather(*tasks)
    imagens = [r for r in results if r]

    if not imagens:
        await context.bot.send_message(chat_id, "❌ Erro imagens.")
        return

    # 4. Render
    await context.bot.edit_message_text(chat_id, msg.message_id, text="🎬 Renderizando...")
    video_path = f"{id_proj}/video_final.mp4"
    sucesso, erro = await asyncio.to_thread(renderizar_video_completo_sync, audio_path, imagens, video_path)

    if sucesso:
        await context.bot.send_video(chat_id, open(video_path, 'rb'), caption=f"✅ **VÍDEO PRONTO!**\n{dados['titulo']}")
    else:
        await context.bot.send_message(chat_id, f"❌ Erro Render:\n`{erro}`", parse_mode='Markdown')

    try: shutil.rmtree(id_proj)
    except: pass

if __name__ == '__main__':
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), receber_tema))
    print("🎥 Bot HÍBRIDO Iniciado!")
    app.run_polling()