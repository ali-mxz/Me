module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  const rawSym = (req.query.sym || "BTC").trim();
  const tf = (req.query.tf || "1D").trim();

  let sym = rawSym.split("_").pop().replace("USDT", "").replace("USD", "");
  if (sym === "TON") sym = "GRAM";
  if (sym === "SILVER") sym = "SLVON";
  if (sym === "HG1") sym = "COPXON";
  if (sym === "USOIL") sym = "USOON";
  if (sym === "USDIRR") sym = "USD";
  if (sym === "GOLD") sym = "Emami";

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  try {
    if (!sbUrl || !sbKey) throw new Error("Missing Supabase env");

    const queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(sym)}&timeframe=eq.${encodeURIComponent(tf)}&order=time.desc&limit=1000`;
    const r = await fetch(queryUrl, {
      headers: {
        apikey: sbKey,
        Authorization: `Bearer ${sbKey}`
      }
    });

    if (!r.ok) throw new Error(`Supabase HTTP ${r.status}`);
    const rows = await r.json();

    if (Array.isArray(rows) && rows.length > 0) {
      rows.reverse();
      return res.status(200).json({ symbol: sym, timeframe: tf, candles: rows });
    }

    return res.status(200).json({ symbol: sym, timeframe: tf, candles: [] });
  } catch (e) {
    return res.status(500).json({ error: e.message });
  }
};
