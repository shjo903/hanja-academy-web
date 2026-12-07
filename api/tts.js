/* 카톡·네이버 인앱 브라우저용 발음 MP3 프록시 (2026-12-08)
   인앱 브라우저는 window.speechSynthesis 를 막아 두어서, 앱은 이 주소를 <audio> 로 재생한다.
   구글 번역 TTS 를 서버에서 받아 그대로 흘려보내므로 CORS·리퍼러 문제가 없다.
   사용: /api/tts?lang=ko-KR&text=한자  (lang 은 ko-KR·zh-CN·ja-JP·en-US) */
const MAP = { "ko": "ko", "ko-KR": "ko", "zh-CN": "zh-CN", "zh": "zh-CN", "ja-JP": "ja", "ja": "ja", "en-US": "en", "en": "en" };

module.exports = async function handler(req, res) {
  const q = req.query || {};
  const text = String(q.text || "").slice(0, 120);
  const lang = MAP[String(q.lang || "ko-KR")] || "ko";
  if (!text.trim()) {
    res.status(400).json({ ok: false, error: "text" });
    return;
  }
  const url = "https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=" +
    encodeURIComponent(lang) + "&q=" + encodeURIComponent(text);
  try {
    const r = await fetch(url, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Referer": "https://translate.google.com/",
        "Accept": "audio/mpeg,*/*"
      }
    });
    if (!r.ok) {
      res.status(502).json({ ok: false, error: "upstream " + r.status });
      return;
    }
    const buf = Buffer.from(await r.arrayBuffer());
    if (buf.length < 200) {
      res.status(502).json({ ok: false, error: "empty" });
      return;
    }
    res.setHeader("Content-Type", "audio/mpeg");
    res.setHeader("Content-Length", String(buf.length));
    res.setHeader("Cache-Control", "public, max-age=86400, s-maxage=604800");
    res.status(200).send(buf);
  } catch (e) {
    res.status(502).json({ ok: false, error: String((e && e.message) || e) });
  }
};
