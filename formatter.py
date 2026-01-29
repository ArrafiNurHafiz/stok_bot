from datetime import datetime, timedelta

def format_message(ticker, data, news_data):
    """
    Formats the analysis into the specific Telegram message style required.
    """
    
    if not data:
        return f"⚠️ Gagal mengambil data untuk {ticker}. Pastikan ticker benar."

    # --- Helper Functions ---
    def fmt(val):
        return f"{int(val):,}".replace(",", ".")

    # --- Time Setup (WIB = UTC+7) ---
    # Assuming server time might be UTC, we adjust manually just in case
    # If server is already local, this might double add, but usually safe to assume UTC base in cloud
    # But let's check system time first. For now, we'll just format the current time
    # A robust way is just using the server time if we assume user's env is used. 
    # Let's use standard datetime.now() assuming the user runs it on their machine with correct time
    # OR we force UTC+7 relative to UTC.
    
    utc_now = datetime.utcnow()
    wib_now = utc_now + timedelta(hours=7)
    date_str = wib_now.strftime("%A, %d %B %Y | %H:%M WIB")
    
    # Translate Day/Month to ID (Simple replacements)
    replacements = {
        "Monday": "Senin", "Tuesday": "Selasa", "Wednesday": "Rabu", "Thursday": "Kamis", "Friday": "Jumat", "Saturday": "Sabtu", "Sunday": "Minggu",
        "January": "Januari", "February": "Februari", "March": "Maret", "April": "April", "May": "Mei", "June": "Juni",
        "July": "Juli", "August": "Agustus", "September": "September", "October": "Oktober", "November": "November", "December": "Desember"
    }
    for eng, ind in replacements.items():
        date_str = date_str.replace(eng, ind)

    # --- Extract Data ---
    current = data['price']
    support = data['support']
    resistance = data['resistance']
    ma20 = data['ma20']
    ma50 = data['ma50']
    ma200 = data['ma200']
    
    trend = data['trend'] # Bullish, Bearish, Sideways
    vol_status = data['volume_status']
    
    # News / Radar
    radar_active = "AKTIF" if news_data['news'] else "PASIF"
    action_text = news_data['action']
    status_text = news_data['status']

    # --- Plan & Risk Calculation ---
    buy_low = support * 1.005
    buy_high = support * 1.025
    
    # Dynamic Buy Area Adjustment
    if trend == "Bullish" and current > buy_high:
        if current > ma20:
            buy_low = ma20 * 0.99
            buy_high = ma20 * 1.01
            
    target_min = resistance
    if target_min < current * 1.01:
        target_min = current * 1.05 
        
    target_max = target_min * 1.03
    stop_loss = buy_low * 0.97 

    # Percentage Calculations
    avg_buy = (buy_low + buy_high) / 2
    potential_pct = ((target_min - avg_buy) / avg_buy) * 100
    risk_pct = ((avg_buy - stop_loss) / avg_buy) * 100
    
    ratio_icon = "👍 Sehat" if potential_pct > risk_pct else "⚠️ Kurang Menarik"

    # --- Sentiment & Reasons ---
    trend_icon = "🟢" if trend == "Bullish" else "🔴" if trend == "Bearish" else "🟡"
    
    reasons = []
    
    if trend == "Bullish":
        reasons.append("Tren utama naik (Bullish)")
    elif trend == "Bearish":
        reasons.append("Tren utama turun (Bearish)")
        
    if "atas semua MA" in data['position']:
        reasons.append("Posisi harga sangat kuat (> MA20, MA50, MA200)")
    elif "bawah semua MA" in data['position']:
        reasons.append("Tekanan jual tinggi (< semua MA)")
        
    if vol_status == "Menguat" or vol_status == "Menguat Signifikan":
        reasons.append(f"Akumulasi volume ({vol_status})")
        
    if radar_active == "AKTIF":
        reasons.append("Ada sentimen berita M&A/Korporasi")
        
    reason_text = ""
    if reasons:
        reason_text = "- " + "\n  - ".join(reasons)
    else:
        reason_text = "- Menunggu konfirmasi data teknikal"

    # --- Final Output ---
    message = f"""🚨 M&A RADAR – BEI (DETAIL)
🗓 {date_str}

🏢 Emiten: {ticker}
📌 Aksi: {action_text}
📅 Status: {status_text}

📊 DATA HARGA
• Last      : Rp {fmt(current)}
• MA20      : Rp {fmt(ma20)}
• MA50      : Rp {fmt(ma50)}
• MA200     : Rp {fmt(ma200)}
• Posisi    : {data['position']}

📈 TEKNIKAL
• Trend     : {data['trend']}
• Support   : {fmt(support)}
• Resistance: {fmt(resistance)}
• Volume    : {vol_status}

🧠 ANALISIS DAMPAK
• Sentimen  : {trend_icon} {trend.upper()}
• Alasan    :
  {reason_text}

🎯 RENCANA HARGA (TAKTIS)
• Area Beli     : {fmt(buy_low)} – {fmt(buy_high)}
• Target Untung : {fmt(target_min)} – {fmt(target_max)}
• Jual Rugi     : < {fmt(stop_loss)}

⚖️ RISK–REWARD
• Risiko : ±{risk_pct:.1f}%
• Potensi: ±{potential_pct:.1f}%
• Rasio : {ratio_icon}

📢 KESIMPULAN & SARAN
• Sinyal   : {data['recommendation']}
• Risiko   : {data['risk_level']}
• Saran    : {data['action_advice']}

📡 Radar: {radar_active}
"""
    return message
