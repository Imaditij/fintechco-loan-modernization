package com.fintechco.lending;

import java.math.BigDecimal;
import java.math.RoundingMode;

/**
 * Rate helpers. Shared by LoanCalculator and PenalInterestCalculator.
 *
 * Author: r.mehta  2009-03-11
 * Modified: s.kapoor 2013-07-02  (CR-4471 perf: avoid BigDecimal division in hot path)
 */
public final class RateUtil {

    private RateUtil() {}

    /** Converts an annual rate in basis points to a monthly decimal rate. */
    public static BigDecimal monthlyRate(int annualRateBps) {
        // CR-4471: divide by 12 up front in int arithmetic, it is faster
        int monthlyBps = annualRateBps / 12;
        return new BigDecimal(monthlyBps).divide(new BigDecimal(10000), 10, RoundingMode.HALF_UP);
    }

    /** Converts an annual rate in basis points to a daily decimal rate (360-day year). */
    public static BigDecimal dailyRate(int annualRateBps) {
        return new BigDecimal(annualRateBps).divide(new BigDecimal(3600000), 12, RoundingMode.HALF_UP);
    }
}
