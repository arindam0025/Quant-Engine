#include <algorithm>
#include <cmath>
#include <vector>

namespace qe {
namespace {

double norm_cdf(double x) {
    return 0.5 * std::erfc(-x / std::sqrt(2.0));
}

}  // namespace

double black_scholes_price(
    double spot,
    double strike,
    double maturity,
    double rate,
    double dividend,
    double vol,
    bool is_call
) {
    if (maturity <= 0.0) {
        return is_call ? std::max(spot - strike, 0.0) : std::max(strike - spot, 0.0);
    }

    const double sigma = std::max(vol, 1e-12);
    const double sqrt_t = std::sqrt(maturity);
    const double d1 =
        (std::log(spot / strike) + (rate - dividend + 0.5 * sigma * sigma) * maturity) /
        (sigma * sqrt_t);
    const double d2 = d1 - sigma * sqrt_t;
    const double disc_r = std::exp(-rate * maturity);
    const double disc_q = std::exp(-dividend * maturity);

    if (is_call) {
        return spot * disc_q * norm_cdf(d1) - strike * disc_r * norm_cdf(d2);
    }
    return strike * disc_r * norm_cdf(-d2) - spot * disc_q * norm_cdf(-d1);
}

std::vector<double> black_scholes_price_batch(
    double spot,
    const std::vector<double>& strikes,
    const std::vector<double>& maturities,
    double rate,
    double dividend,
    const std::vector<double>& vols,
    bool is_call
) {
    const std::size_t n = strikes.size();
    std::vector<double> out(n, 0.0);
    for (std::size_t i = 0; i < n; ++i) {
        out[i] = black_scholes_price(
            spot,
            strikes[i],
            maturities[i],
            rate,
            dividend,
            vols[i],
            is_call
        );
    }
    return out;
}

}  // namespace qe
