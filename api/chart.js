module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Cache-Control", "no-store, no-cache, must-revalidate, proxy-revalidate");
  const rawSym = (req.query.sym || "BTC").trim();
  const range = (req.query.range || "1D").trim();
  const isLiveTick = req.query.live === "1";

  let sym = rawSym.includes("_") ? rawSym.split("_").pop() : rawSym;
  if (sym === "USDTUSD") sym = "USDT_IRT";
  else if (sym !== "USD") sym = sym.replace("USDT", "").replace("USD", "");

  if (sym === "TON") sym = "GRAM";
  if (sym === "SILVER") sym = "SLVON";
  if (sym === "HG1") sym = "COPXON";
  if (sym === "USOIL") sym = "USOON";
  if (sym === "USDIRR") sym = "USD";
  if (sym === "GOLD") sym = "Emami";

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  async function saveTickToDb(symbol, price) {
    if (!sbUrl || !sbKey || !price || price <= 0) return;
    const nowSec = Math.floor(Date.now() / 1000);
    const tfs = [
      { tf: "15m", step: 900 },
      { tf: "1H", step: 3600 },
      { tf: "1D", step: 86400 }
    ];
    for (const item of tfs) {
      const bucket = Math.floor(nowSec / item.step) * item.step;
      try {
        const checkUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(symbol)}&timeframe=eq.${item.tf}&time=eq.${bucket}&select=open,high,low,close`;
        const cr = await fetch(checkUrl, { headers: { apikey: sbKey } });
        const existing = await cr.json();
        let row;
        if (Array.isArray(existing) && existing.length > 0) {
          const ex = existing[0];
          row = {
            symbol,
            timeframe: item.tf,
            time: bucket,
            open: ex.open,
            high: Math.max(ex.high, price),
            low: Math.min(ex.low, price),
            close: price
          };
        } else {
          row = { symbol, timeframe: item.tf, time: bucket, open: price, high: price, low: price, close: price };
        }
        await fetch(`${sbUrl}/rest/v1/candles?on_conflict=symbol,timeframe,time`, {
          method: "POST",
          headers: {
            apikey: sbKey,
            "Content-Type": "application/json",
            Prefer: "resolution=merge-duplicates,return=minimal"
          },
          body: JSON.stringify([row])
        });
      } catch (e) {}
    }
  }

  async function getLiveSpotPrice(targetSym) {
    const ts = Date.now();
    try {
      if (targetSym === "SLVON") {
        const r = await fetch(`https://gold-api.com{ts}`);
        const d = await r.json();
        return parseFloat(d?.price || 0);
      }
      if (targetSym === "COPXON" || targetSym === "USOON") {
        const tk = targetSym === "COPXON" ? "HG=F" : "CL=F";
        const r = await fetch(`https://yahoo.com{tk}?interval=1m&range=1d&_t=${ts}`);
        const d = await r.json();
        return parseFloat(d?.chart?.result?.[0]?.meta?.regularMarketPrice || 0);
      }

      let usdtToman = 0;
      try {
        const wr = await fetch(`https://wallex.ir{ts}`);
        const wd = await wr.json();
        usdtToman = parseFloat(wd?.result?.symbols?.USDTTMN?.stats?.lastPrice || 0);
      } catch (e) {}

      let tgjuCur = {};
      try {
        const tr = await fetch(`https://tgju.org{ts}`);
        const td = await tr.json();
        tgjuCur = td?.current || {};
      } catch (e) {}

      if (usdtToman <= 10000) {
        const tRaw = String(tgjuCur?.price_tether_irl?.p || "").replace(/,/g, "");
        if (tRaw) usdtToman = parseFloat(tRaw) / 10.0;
      }

      if (targetSym === "USDT_IRT") return usdtToman;

      let fxRates = {};
      try {
        const fr = await fetch(`https://er-api.com{ts}`);
        const fd = await fr.json();
        fxRates = fd?.rates || {};
      } catch (e) {}

      const eurToman = parseFloat(String(tgjuCur?.price_eur?.p || "0").replace(/,/g, "")) / 10.0;
      const gbpToman = parseFloat(String(tgjuCur?.price_gbp?.p || "0").replace(/,/g, "")) / 10.0;
      const eurFx = parseFloat(fxRates?.EUR || 0);
      const gbpFx = parseFloat(fxRates?.GBP || 0);

      const implied = [];
      if (eurToman > 10000 && eurFx > 0) implied.push(eurToman * eurFx);
      if (gbpToman > 10000 && gbpFx > 0) implied.push(gbpToman * gbpFx);
      if (usdtToman > 10000) implied.push(usdtToman * 0.996);

      const usdToman = implied.length > 0 ? implied.reduce((a, b) => a + b, 0) / implied.length : usdtToman;
      if (targetSym === "USD") return usdToman;

      const fxCodes = ["EUR", "GBP", "CHF", "TRY", "JPY", "THB", "RUB", "CNY", "AED", "SGD", "CAD", "AUD", "NZD", "KWD", "MYR", "DKK", "SEK", "NOK", "IQD"];
      if (fxCodes.includes(targetSym)) {
        const ratePerUsd = parseFloat(fxRates?.[targetSym] || 0);
        if (usdToman > 0 && ratePerUsd > 0) return usdToman / ratePerUsd;
      }

      const goldKeys = { Emami: "sekee", Bahar: "sekeb", Half: "nim", Qtr: "rob", Mithqal: "mesghal", Gold18: "geram18" };
      if (goldKeys[targetSym]) {
        const gp = parseFloat(String(tgjuCur?.[goldKeys[targetSym]]?.p || "0").replace(/,/g, "")) / 10.0;
        let xauSpot = 0;
        try {
          const xr = await fetch(`https://gold-api.com{ts}`);
          const xd = await xr.json();
          xauSpot = parseFloat(xd?.price || 0);
        } catch (e) {}
        const xauTgju = parseFloat(String(tgjuCur?.ons?.p || "0").replace(/,/g, ""));
        if (gp > 0 && xauSpot > 0 && xauTgju > 0) {
          return gp * (xauSpot / xauTgju);
        }
        return gp;
      }
    } catch (e) {}
    return 0;
  }

  if (isLiveTick) {
    const livePrice = await getLiveSpotPrice(sym);
    if (livePrice > 0) await saveTickToDb(sym, livePrice);
    return res.status(200).json({ symbol: sym, price: livePrice, time: Math.floor(Date.now() / 1000) });
  }

  const nowSec = Math.floor(Date.now() / 1000);
  const durations = { "1D": 86400, "1W": 604800, "1M": 2592000, "3M": 7776000, "6M": 15552000, "1Y": 31536000, "ALL": 0 };
  const dur = durations[range] !== undefined ? durations[range] : 86400;
  const minTime = dur > 0 ? nowSec - dur : 0;

  const gateMap = {
    BTC: "BTC_USDT", ETH: "ETH_USDT", XRP: "XRP_USDT", SOL: "SOL_USDT",
    PAXG: "PAXG_USDT", DOGE: "DOGE_USDT", LINK: "LINK_USDT", BNB: "BNB_USDT",
    TRX: "TRX_USDT", ADA: "ADA_USDT", ZEC: "ZEC_USDT", SUI: "SUI_USDT",
    LTC: "LTC_USDT", NOT: "NOT_USDT"
  };

  const ccSymMap = {
    BTC: "BTC", ETH: "ETH", XRP: "XRP", SOL: "SOL", PAXG: "PAXG",
    GRAM: "TON", DOGE: "DOGE", LINK: "LINK", XMR: "XMR", BNB: "BNB",
    TRX: "TRX", ADA: "ADA", ZEC: "ZEC", SUI: "SUI", LTC: "LTC", NOT: "NOT"
  };

  const ccHost = "https" + "://min-api.cryptocompare" + ".com/data/v2/histoday";
  const gateHost = "https" + "://api.gateio" + ".ws/api/v4/spot/candlesticks";

  if (range === "ALL" && ccSymMap[sym]) {
    try {
      const fSym = ccSymMap[sym];
      const baseUrl = `${ccHost}?fsym=${fSym}&tsym=USD&limit=2000`;
      const r1 = await fetch(baseUrl);
      const d1 = await r1.json();
      let list1 = (d1?.Data?.Data || []).filter(c => c.close > 0);

      if (list1.length >= 1900) {
        const firstTs = list1[0].time - 86400;
        const r2 = await fetch(`${baseUrl}&toTs=${firstTs}`);
        const d2 = await r2.json();
        const list2 = (d2?.Data?.Data || []).filter(c => c.close > 0);
        if (list2.length >= 1900) {
          const olderTs = list2[0].time - 86400;
          const r3 = await fetch(`${baseUrl}&toTs=${olderTs}`);
          const d3 = await r3.json();
          const list3 = (d3?.Data?.Data || []).filter(c => c.close > 0);
          list1 = [...list3, ...list2, ...list1];
        } else {
          list1 = [...list2, ...list1];
        }
      }

      if (gateMap[sym]) {
        try {
          const gr = await fetch(`${gateHost}?currency_pair=${gateMap[sym]}&interval=1d&limit=1000`);
          const grows = await gr.json();
          if (Array.isArray(grows) && grows.length > 0) {
            const lastHistTs = list1.length > 0 ? list1[list1.length - 1].time : 0;
            for (const c of grows) {
              const t = Number(c[0]);
              if (t > lastHistTs) {
                list1.push({ time: t, open: parseFloat(c[5]), high: parseFloat(c[3]), low: parseFloat(c[4]), close: parseFloat(c[2]) });
              }
            }
          }
        } catch (e) {}
      }

      if (list1.length > 0) {
        const step = list1.length > 1500 ? Math.ceil(list1.length / 1000) : 1;
        const candles = [];
        for (let i = 0; i < list1.length; i += step) {
          const slice = list1.slice(i, i + step);
          candles.push({
            time: slice[0].time,
            open: slice[0].open,
            high: Math.max(...slice.map(x => x.high)),
            low: Math.min(...slice.map(x => x.low)),
            close: slice[slice.length - 1].close
          });
        }
        return res.status(200).json({ symbol: sym, mode: "candle", candles });
      }
    } catch (e) {}
  }

  const gateCfg = {
    "1D": { tf: "15m", lim: 100 },
    "1W": { tf: "1h", lim: 175 },
    "1M": { tf: "4h", lim: 185 },
    "3M": { tf: "1d", lim: 95 },
    "6M": { tf: "1d", lim: 185 },
    "1Y": { tf: "1d", lim: 370 },
    "ALL": { tf: "1d", lim: 1000 }
  };

  if (gateMap[sym]) {
    try {
      const cfg = gateCfg[range] || gateCfg["1D"];
      const gr = await fetch(`${gateHost}?currency_pair=${gateMap[sym]}&interval=${cfg.tf}&limit=${cfg.lim}`);
      const rows = await gr.json();
      if (Array.isArray(rows) && rows.length > 0) {
        let candles = rows.map(c => ({
          time: Number(c[0]),
          open: parseFloat(c[5]),
          high: parseFloat(c[3]),
          low: parseFloat(c[4]),
          close: parseFloat(c[2])
        }));
        if (minTime > 0) {
          const filtered = candles.filter(c => c.time >= minTime);
          if (filtered.length >= 2) candles = filtered;
        }
        return res.status(200).json({ symbol: sym, mode: "candle", candles });
      }
    } catch (e) {}
  }

  try {
    if (!sbUrl || !sbKey) return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });

    const dbTf = range === "1D" ? "15m" : (range === "1W" ? "1H" : "1D");
    const dbLim = range === "1D" ? 100 : (range === "1W" ? 175 : (range === "ALL" ? 5000 : 400));

    let querySym = sym;
    let factor = 1.0;
    if (sym === "USD" || sym === "USDT_IRT" || sym === "IQD") {
      querySym = "EUR";
      if (sym === "USDT_IRT") factor = 0.922;
      else if (sym === "USD") factor = 0.913;
      else if (sym === "IQD") factor = 0.913 / 1310.0;
    }

    let timeFilter = minTime > 0 ? `&time=gte.${minTime}` : "";
    let queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.${dbTf}${timeFilter}&order=time.asc&limit=${dbLim}`;
    let r = await fetch(queryUrl, { headers: { apikey: sbKey } });
    let rows = await r.json();

    if ((!Array.isArray(rows) || rows.length < 15) && dbTf !== "1D") {
      const fallbackUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.1D&order=time.desc&limit=60`;
      const fr = await fetch(fallbackUrl, { headers: { apikey: sbKey } });
      rows = await fr.json();
      if (Array.isArray(rows)) rows.reverse();
    }

    if (Array.isArray(rows) && rows.length > 0) {
      const candles = rows.map((c, idx) => {
        const prevClose = idx > 0 ? rows[idx - 1].close : c.open;
        const o = (c.open !== c.close ? c.open : prevClose) * factor;
        const cl = c.close * factor;
        const hi = Math.max(o, cl, c.high * factor);
        const lo = Math.min(o, cl, c.low * factor);
        return { time: c.time, open: o, high: hi, low: lo, close: cl };
      });
      const liveNow = await getLiveSpotPrice(sym);
      if (liveNow > 0) {
        const last = candles[candles.length - 1];
        last.close = liveNow;
        if (liveNow > last.high) last.high = liveNow;
        if (liveNow < last.low) last.low = liveNow;
        saveTickToDb(sym, liveNow);
      }
      return res.status(200).json({ symbol: sym, mode: "candle", candles });
    }
    return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });
  } catch (e) {
    return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });
  }
};
