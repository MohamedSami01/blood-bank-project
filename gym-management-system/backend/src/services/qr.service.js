const path = require('path');
const fs = require('fs');
const QRCode = require('qrcode');

const QR_DIR = path.join(__dirname, '..', '..', 'qr');
if(!fs.existsSync(QR_DIR)) fs.mkdirSync(QR_DIR, { recursive: true });

async function generateMemberQr(memberId){
  const filename = `qr_${memberId}.png`;
  const filepath = path.join(QR_DIR, filename);
  const qrData = String(memberId);
  // generate PNG file
  await QRCode.toFile(filepath, qrData, { type: 'png', margin: 2, width: 300 });
  return filename;
}

module.exports = { generateMemberQr };
