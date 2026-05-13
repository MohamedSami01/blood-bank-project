const Member = require('../models/member.model');
const Payment = require('../models/payment.model');
const mongoose = require('mongoose');

async function getStats(){
  const today = new Date();
  const totalMembers = await Member.countDocuments();
  const activeMembers = await Member.countDocuments({ active: true });
  const expiredMembers = await Member.countDocuments({ subscriptionExpiry: { $lt: today } });

  // monthly income for current month
  const startOfMonth = new Date(today.getFullYear(), today.getMonth(), 1);
  const monthlyIncomeAgg = await Payment.aggregate([
    { $match: { createdAt: { $gte: startOfMonth } } },
    { $group: { _id: null, total: { $sum: '$amount' } } }
  ]);
  const monthlyIncome = (monthlyIncomeAgg[0] && monthlyIncomeAgg[0].total) || 0;

  return { totalMembers, activeMembers, expiredMembers, monthlyIncome };
}

async function getRevenueMonthly(months = 12){
  const now = new Date();
  const start = new Date(now.getFullYear(), now.getMonth() - (months-1), 1);

  const agg = await Payment.aggregate([
    { $match: { createdAt: { $gte: start } } },
    {
      $group: {
        _id: { year: { $year: '$createdAt' }, month: { $month: '$createdAt' } },
        total: { $sum: '$amount' }
      }
    },
    { $sort: { '_id.year': 1, '_id.month': 1 } }
  ]);

  // build months array
  const result = [];
  for(let i=0;i<months;i++){
    const d = new Date(now.getFullYear(), now.getMonth() - (months-1) + i, 1);
    const label = `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;
    result.push({ label, total: 0 });
  }

  agg.forEach(item => {
    const y = item._id.year;
    const m = item._id.month; // 1-12
    const label = `${y}-${String(m).padStart(2,'0')}`;
    const idx = result.findIndex(r => r.label === label);
    if(idx >= 0) result[idx].total = item.total;
  });

  return result;
}

async function getExpiring(nextDays = 3){
  const today = new Date();
  const end = new Date();
  end.setDate(today.getDate() + nextDays);

  const expiring = await Member.find({ subscriptionExpiry: { $gte: today, $lte: end } }).sort({ subscriptionExpiry: 1 }).limit(50).exec();
  const expired = await Member.find({ subscriptionExpiry: { $lt: today } }).sort({ subscriptionExpiry: -1 }).limit(50).exec();

  return { expiring, expired };
}

module.exports = { getStats, getRevenueMonthly, getExpiring };
