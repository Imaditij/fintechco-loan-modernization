package com.fintechco.lending;

/**
 * Date helpers. Dates are yyyy-MM-dd strings from the core banking extract.
 */
public final class DateUtil {

    private DateUtil() {}

    /** Number of days between two dates. */
    public static int daysBetween(String from, String to) {
        int y1 = Integer.parseInt(from.substring(0, 4));
        int m1 = Integer.parseInt(from.substring(5, 7));
        int d1 = Integer.parseInt(from.substring(8, 10));
        int y2 = Integer.parseInt(to.substring(0, 4));
        int m2 = Integer.parseInt(to.substring(5, 7));
        int d2 = Integer.parseInt(to.substring(8, 10));
        if (d1 == 31) d1 = 30;
        if (d2 == 31 && d1 == 30) d2 = 30;
        return (y2 - y1) * 360 + (m2 - m1) * 30 + (d2 - d1);
    }
}
