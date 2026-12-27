// node herramientas/banderas.js <carpeta flags/4x3 de flag-icons> datos/mundo/paises.json salida.png 128 88   (despues se pasa a 200 colores)
// Rasteriza las banderas (flag-icons, MIT) en una hoja de 16 columnas; el orden es el de datos/mundo/paises.json
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const [,, dir, paises, sal, W, H] = process.argv; const w = +W, h = +H, P = JSON.parse(fs.readFileSync(paises, 'utf8')), col = 16, fil = Math.ceil(P.length / col); let falta = [];
let html = `<body style="margin:0;background:#888;width:${w * col}px;height:${h * fil}px;position:relative">`;
P.forEach((p, i) => { const f = path.join(dir, p.c.toLowerCase() + '.svg'); if (!fs.existsSync(f)) { falta.push(p.c); return; } html += `<img style="position:absolute;left:${i % col * w}px;top:${Math.floor(i / col) * h}px;width:${w}px;height:${h}px;object-fit:fill" src="data:image/svg+xml;base64,${Buffer.from(fs.readFileSync(f, 'utf8').replace('<svg ', '<svg preserveAspectRatio="none" ')).toString('base64')}">`; });
(async () => { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: w * col, height: h * fil }, deviceScaleFactor: 1, javaScriptEnabled: false }); await p.setContent(html); await p.waitForTimeout(800); await p.screenshot({ path: sal }); await b.close(); console.log(P.length, 'faltan', falta.join(' ')); })();
