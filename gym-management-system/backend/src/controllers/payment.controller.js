const paymentService = require('../services/payment.service');

exports.create = async (req, res, next) => {
  try{
    const { memberId, amount, subscriptionId, startDate } = req.body;
    if(!memberId || !amount){ const e = new Error('memberId and amount are required'); e.status = 400; return next(e); }
    const { payment, receiptFilename } = await paymentService.createPayment({ memberId, amount, subscriptionId, startDate, createdBy: req.user.id });
    const downloadUrl = `${req.protocol}://${req.get('host')}/receipts/${receiptFilename}`;
    return res.status(201).json({ success: true, message: 'Payment created', data: { payment, receiptUrl: downloadUrl } });
  }catch(err){ return next(err) }
};

exports.list = async (req, res, next) => {
  try{
    const items = await paymentService.listPayments();
    return res.json({ success: true, message: 'Payments fetched', data: items });
  }catch(err){ return next(err) }
};

exports.get = async (req, res, next) => {
  try{
    const p = await paymentService.getPayment(req.params.id);
    if(!p){ const e = new Error('Payment not found'); e.status = 404; return next(e); }
    return res.json({ success: true, message: 'Payment fetched', data: p });
  }catch(err){ return next(err) }
};

exports.delete = async (req, res, next) => {
  try{
    const p = await paymentService.deletePayment(req.params.id);
    if(!p){ const e = new Error('Payment not found'); e.status = 404; return next(e); }
    return res.json({ success: true, message: 'Payment deleted' });
  }catch(err){ return next(err) }
};
