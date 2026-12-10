package com.fintechco.lending;

import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.List;

/**
 * Builds the amortization schedule for a fixed-rate consumer loan.
 * Standard reducing-balance EMI.
 *
 * NOTE: do not change without sign-off from Retail Lending Ops. Statements depend on this.
 */
public class LoanCalculator {

    public static class Installment {
        public int number;
        public BigDecimal payment;
        public BigDecimal interest;
        public BigDecimal principal;
        public BigDecimal balance;
    }

    /** Monthly payment, rounded to the cent. */
    public static BigDecimal monthlyPayment(BigDecimal principal, int annualRateBps, int tenureMonths) {
        BigDecimal r = RateUtil.monthlyRate(annualRateBps);
        if (r.signum() == 0) {
            return MoneyUtil.toCents(principal.divide(new BigDecimal(tenureMonths), 10, RoundingMode.HALF_UP));
        }
        MathContext mc = new MathContext(20, RoundingMode.HALF_UP);
        BigDecimal onePlusRPowN = BigDecimal.ONE.add(r).pow(tenureMonths, mc);
        BigDecimal emi = principal.multiply(r, mc).multiply(onePlusRPowN, mc)
                .divide(onePlusRPowN.subtract(BigDecimal.ONE), mc);
        return MoneyUtil.toCents(emi);
    }

    public static List<Installment> schedule(BigDecimal principal, int annualRateBps, int tenureMonths) {
        BigDecimal r = RateUtil.monthlyRate(annualRateBps);
        BigDecimal payment = monthlyPayment(principal, annualRateBps, tenureMonths);
        List<Installment> rows = new ArrayList<Installment>();
        BigDecimal balance = principal;
        for (int i = 1; i <= tenureMonths; i++) {
            Installment row = new Installment();
            row.number = i;
            row.interest = MoneyUtil.interestToCents(balance.multiply(r));
            if (i == tenureMonths) {
                // final installment clears whatever is left
                row.principal = balance;
                row.payment = balance.add(row.interest);
            } else {
                row.payment = payment;
                row.principal = payment.subtract(row.interest);
            }
            balance = balance.subtract(row.principal);
            row.balance = balance;
            rows.add(row);
        }
        return rows;
    }
}
