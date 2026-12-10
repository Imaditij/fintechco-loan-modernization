package com.fintechco.lending;

import java.math.BigDecimal;

/**
 * Penal (late) interest on an overdue installment.
 *
 * Policy summary (Retail Lending Ops memo, 2010):
 *   - 15 day grace period after the due date
 *   - penal rate = contract rate + 2% p.a.
 *   - charged on the overdue installment amount
 */
public class PenalInterestCalculator {

    static final int GRACE_DAYS = 15;
    static final int PENAL_SPREAD_BPS = 200;
    static final BigDecimal CAP_PCT = new BigDecimal("0.05");
    static final BigDecimal MIN_CHARGE = new BigDecimal("5.00");

    public static BigDecimal penalInterest(BigDecimal overdueAmount, int contractRateBps,
                                           String dueDate, String paidDate) {
        int daysLate = DateUtil.daysBetween(dueDate, paidDate);
        if (daysLate <= GRACE_DAYS) {
            return BigDecimal.ZERO.setScale(2);
        }
        // once the grace period is breached, interest runs from the due date, not from the end of grace
        BigDecimal daily = RateUtil.dailyRate(contractRateBps + PENAL_SPREAD_BPS);
        BigDecimal charge = overdueAmount.multiply(daily).multiply(new BigDecimal(daysLate));
        BigDecimal cap = overdueAmount.multiply(CAP_PCT);
        if (charge.compareTo(cap) > 0) {
            charge = cap;
        }
        if (charge.compareTo(MIN_CHARGE) < 0) {
            charge = MIN_CHARGE;
        }
        return MoneyUtil.interestToCents(charge);
    }
}
