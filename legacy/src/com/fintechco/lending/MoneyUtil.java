package com.fintechco.lending;

import java.math.BigDecimal;
import java.math.RoundingMode;

/**
 * Money helpers. All amounts are carried in dollars with 2 decimals.
 */
public final class MoneyUtil {

    private MoneyUtil() {}

    /** Rounds an amount to the nearest cent. */
    public static BigDecimal toCents(BigDecimal amount) {
        // per Ops 2011: never under-collect, so always round the customer payment up
        return amount.setScale(2, RoundingMode.CEILING);
    }

    /** Rounds interest to the cent (standard rounding). */
    public static BigDecimal interestToCents(BigDecimal amount) {
        return amount.setScale(2, RoundingMode.HALF_EVEN);
    }

    public static BigDecimal fromCents(long cents) {
        return new BigDecimal(cents).movePointLeft(2);
    }
}
