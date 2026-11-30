module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  const rawSym = (req.query.sym || "BTC").trim();
  const tf = (req.query.tf || "1D").trim();

  let sym = rawSym.includes("_") ? rawSym.split("_").pop() : rawSym;
  sym = sym.replace("USDT", "").replace("USD", "");
  if (sym === "TON") sym = "GRAM";
  if (sym === "SILVER") sym = "SLVON";
  if (sym === "HG1") sym = "COPXON";
  if (sym === "USOIL") sym = "USOON";
  if (sym === "USDIRR") sym = "USD";
  if (sym === "GOLD") sym = "Emami";

  const cryptoPairs = {
    BTC: "BTC_USDT", ETH: "ETH_USDT", XRP: "XRP_USDT", SOL: "SOL_USDT",
    PAXG: "PAXG_USDT", GRAM: "TON_USDT", DOGE: "DOGE_USDT", LINK: "LINK_USDT",
    XMR: "XMR_USDT", BNB: "BNB_USDT", TRX: "TRX_USDT", ADA: "ADA_USDT",
    ZEC: "ZEC_USDT", SUI: "SUI_USDT", LTC: "LTC_USDT", NOT: "NOT_USDT"
  };

  if (cryptoPairs[sym]) {
    const tfMap = {
      "1m": "1m", "5m": "5m", "15m": "15m", "1H": "1h",
      "4H": "4h", "1D": "1d", "1W": "7d", "ALL": "7d"
    };
    const interval = tfMap[tf] || "1d";
    const limit = tf === "ALL" ? 500 : 300;
    try {
      const url = `https://gateio.ws{cryptoPairs[sym]}&interval=${interval}&limit=${limit}`;
      const r = await fetch(url);
      const rows = await r.json();
      if (Array.isArray(rows) && rows.length > 0) {
        const candles = rows.map(c => ({
          time: Number(c.at(0)),
          open: parseFloat(c.at(5)),
          high: parseFloat(c.at(3)),
          low: parseFloat(c.at(4)),
          close: parseFloat(c.at(2))
        }));
        return res.status(200).json({ symbol: sym, category: "crypto", candles });
      }
    } catch (e) {}
  }

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  try {
    const dbTf = (tf === "1W" || tf === "ALL") ? "1D" : tf;
    const lim = tf === "ALL" ? 2500 : 500;
    const queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(sym)}&timeframe=eq.${encodeURIComponent(dbTf)}&order=time.desc&limit=${lim}`;
    const r = await fetch(queryUrl, { headers: { apikey: sbKey } });
    let rows = await r.json();

    if ((!Array.isArray(rows) || rows.length < 3) && dbTf !== "1D") {
      const fallbackUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(sym)}&timeframe=eq.1D&order=time.desc&limit=500`;
      const fr = await fetch(fallbackUrl, { headers: { apikey: sbKey } });
      rows = await fr.json();
    }

    if (Array.isArray(rows) && rows.length > 0) {
      rows.reverse();
      const cleaned = [];
      let lastT = 0;
      for (const item of rows) {
        const t = Number(item.time);
        if (t > lastT) {
          cleaned.push({
            time: t,
            open: Number(item.open),
            high: Number(item.high),
            low: Number(item.low),
            close: Number(item.close)
          });
          lastT = t;
        }
      }
      const goldList = ["Emami", "Bahar", "Half", "Qtr", "Mithqal", "Gold18"];
      const cat = goldList.includes(sym) ? "gold" : "fiat";
      return res.status(200).json({ symbol: sym, category: cat, candles: cleaned });
    }

    return res.status(200).json({ symbol: sym, category: "fiat", candles: [] });
  } catch (e) {
    return res.status(500).json({ error: e.message });
  }
};
