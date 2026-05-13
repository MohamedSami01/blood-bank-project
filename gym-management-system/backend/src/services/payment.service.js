const fs = require('fs');
const path = require('path');
const PDFDocument = require('pdfkit');
const Payment = require('../models/payment.model');
const Member = require('../models/member.model');
const Subscription = require('../models/subscription.model');

const RECEIPT_DIR = path.join(__dirname, '..', '..', 'receipts');
if(!fs.existsSync(RECEIPT_DIR)) fs.mkdirSync(RECEIPT_DIR, { recursive: true });

async function createPayment({ memberId, amount, subscriptionId, startDate, createdBy }){
  const subscription = subscriptionId ? await Subscription.findById(subscriptionId) : null;
  const start = startDate ? new Date(startDate) : new Date();
  let expiry = null;
  if(subscription && subscription.durationDays){
    expiry = new Date(start.getTime() + subscription.durationDays * 24 * 60 * 60 * 1000);
  }

  const payment = new Payment({ member: memberId, amount, subscription: subscriptionId, startDate: start, expiryDate: expiry, createdBy });
  await payment.save();

  // update member subscription and expiry
  const member = await Member.findById(memberId);
  if(member){
    if(subscriptionId) member.subscription = subscriptionId;
    if(expiry) member.subscriptionExpiry = expiry;
    await member.save();
  }

  // generate receipt pdf
  const receiptFilename = await generateReceiptPdf({ payment, member, subscription });
  payment.receiptFilename = receiptFilename;
  await payment.save();

  return { payment, receiptFilename };
}

async function generateReceiptPdf({ payment, member, subscription }){
  return new Promise((resolve, reject) => {
    try{
      const filename = `receipt_${payment._id}.pdf`;
      const filepath = path.join(RECEIPT_DIR, filename);
      const doc = new PDFDocument({ margin: 50 });
      const stream = fs.createWriteStream(filepath);
      doc.pipe(stream);

      doc.fontSize(20).text('Gym Payment Receipt', { align: 'center' });
      doc.moveDown();

      doc.fontSize(12).text(`Receipt ID: ${payment._id}`);
      doc.text(`Date: ${new Date(payment.createdAt).toLocaleString()}`);
      doc.moveDown();

      doc.text(`Member: ${member ? member.fullName : 'Unknown'}`);
      doc.text(`Member ID: ${member ? member._id : ''}`);
      doc.moveDown();

      doc.text(`Subscription: ${subscription ? subscription.name : (payment.subscription || '-')}`);
      doc.text(`Amount: ${payment.amount}`);
      doc.text(`Start Date: ${payment.startDate ? new Date(payment.startDate).toLocaleDateString() : '-'}`);
      doc.text(`Expiry Date: ${payment.expiryDate ? new Date(payment.expiryDate).toLocaleDateString() : '-'}`);
      doc.moveDown();

      doc.text('Thank you for your payment.', { align: 'center' });
      doc.end();

      stream.on('finish', () => resolve(filename));
      stream.on('error', reject);
    }catch(err){ reject(err) }
  });
}

async function listPayments(){
  return Payment.find().populate('member subscription createdBy').sort({ createdAt: -1 }).exec();
}

async function getPayment(id){
  return Payment.findById(id).populate('member subscription createdBy').exec();
}

async function deletePayment(id){
  const p = await Payment.findByIdAndDelete(id).exec();
  return p;
}

module.exports = { createPayment, listPayments, getPayment, deletePayment };
