package com.fintechco.lending;

import java.io.BufferedReader;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.math.BigDecimal;
import java.util.List;

/**
 * Nightly batch entry point.
 * Input CSV : case_id,principal_cents,annual_rate_bps,tenure_months,due_date,paid_date
 * Output CSV: case_id,monthly_payment,first_interest,final_payment,total_interest,penal_interest
 *
 * Penal interest is computed on installment 1, due on due_date and paid on paid_date.
 */
public class BatchRunner {

    public static void main(String[] args) throws Exception {
        if (args.length != 2) {
            System.err.println("usage: BatchRunner <in.csv> <out.csv>");
            System.exit(1);
        }
        BufferedReader in = new BufferedReader(new FileReader(args[0]));
        PrintWriter out = new PrintWriter(new FileWriter(args[1]));
        out.println("case_id,monthly_payment,first_interest,final_payment,total_interest,penal_interest");
        String line = in.readLine(); // header
        while ((line = in.readLine()) != null) {
            if (line.trim().length() == 0) continue;
            String[] f = line.split(",");
            String caseId = f[0];
            BigDecimal principal = MoneyUtil.fromCents(Long.parseLong(f[1]));
            int rateBps = Integer.parseInt(f[2]);
            int tenure = Integer.parseInt(f[3]);
            List<LoanCalculator.Installment> rows = LoanCalculator.schedule(principal, rateBps, tenure);
            BigDecimal total = BigDecimal.ZERO;
            for (LoanCalculator.Installment r : rows) total = total.add(r.interest);
            LoanCalculator.Installment first = rows.get(0);
            LoanCalculator.Installment last = rows.get(rows.size() - 1);
            BigDecimal penal = PenalInterestCalculator.penalInterest(first.payment, rateBps, f[4], f[5]);
            out.println(caseId + "," + first.payment.toPlainString() + "," + first.interest.toPlainString() + ","
                    + last.payment.toPlainString() + "," + total.toPlainString() + "," + penal.toPlainString());
        }
        in.close();
        out.close();
    }
}
