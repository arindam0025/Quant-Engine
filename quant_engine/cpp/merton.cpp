#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <random>
#include <vector>

namespace qe {

double black_scholes_price(
    double spot,
    double strike,
    double maturity,
    double rate,
    double dividend,
    double vol,
    bool is_call
);

namespace {

double poisson_weight(double lambda_t, int n) {
    return std::exp(-lambda_t + n * std::log(lambda_t) - std::lgamma(n + 1.0));
}

}  // namespace

double merton_price_series(
    double spot,
    double strike,
    double maturity,
    double rate,
    double dividend,
    double sigma,
    double lambda,
    double mu_j,
    double sigma_j,
    bool is_call,
    int max_terms
) {
    if (maturity <= 0.0) {
        return black_scholes_price(spot, strike, maturity, rate, dividend, sigma, is_call);
    }

    const double kappa = std::exp(mu_j + 0.5 * sigma_j * sigma_j) - 1.0;
    const double lambda_t = std::max(lambda * maturity, 1e-12);

    double price = 0.0;
    for (int n = 0; n < max_terms; ++n) {
        const double w_n = poisson_weight(lambda_t, n);
        const double sigma_n_sq = sigma * sigma + (n * sigma_j * sigma_j) / maturity;
        const double sigma_n = std::sqrt(std::max(sigma_n_sq, 1e-12));
        const double r_n = rate - lambda * kappa + (n * mu_j) / maturity;
        price += w_n * black_scholes_price(spot, strike, maturity, r_n, dividend, sigma_n, is_call);
    }
    return price;
}

std::vector<double> merton_price_series_batch(
    double spot,
    const std::vector<double>& strikes,
    const std::vector<double>& maturities,
    double rate,
    double dividend,
    double sigma,
    double lambda,
    double mu_j,
    double sigma_j,
    bool is_call,
    int max_terms
) {
    const std::size_t n = strikes.size();
    std::vector<double> out(n, 0.0);
    for (std::size_t i = 0; i < n; ++i) {
        out[i] = merton_price_series(
            spot,
            strikes[i],
            maturities[i],
            rate,
            dividend,
            sigma,
            lambda,
            mu_j,
            sigma_j,
            is_call,
            max_terms
        );
    }
    return out;
}

double merton_price_monte_carlo(
    double spot,
    double strike,
    double maturity,
    double rate,
    double dividend,
    double sigma,
    double lambda,
    double mu_j,
    double sigma_j,
    bool is_call,
    int paths,
    std::uint64_t seed,
    bool antithetic
) {
    if (maturity <= 0.0 || paths <= 0) {
        return black_scholes_price(spot, strike, maturity, rate, dividend, sigma, is_call);
    }

    std::mt19937_64 rng(seed);
    std::normal_distribution<double> normal(0.0, 1.0);
    std::poisson_distribution<int> poisson(lambda * maturity);

    const double kappa = std::exp(mu_j + 0.5 * sigma_j * sigma_j) - 1.0;
    const double drift = (rate - dividend - lambda * kappa - 0.5 * sigma * sigma) * maturity;
    const double vol_t = sigma * std::sqrt(maturity);

    const int effective_paths = antithetic ? std::max(1, paths / 2) : paths;
    double payoff_sum = 0.0;
    int counted = 0;

    for (int i = 0; i < effective_paths; ++i) {
        const double z = normal(rng);
        const int n_jump = poisson(rng);

        double jump_sum = 0.0;
        for (int j = 0; j < n_jump; ++j) {
            jump_sum += mu_j + sigma_j * normal(rng);
        }

        const double log_s1 = std::log(spot) + drift + vol_t * z + jump_sum;
        const double st1 = std::exp(log_s1);
        const double payoff1 = is_call ? std::max(st1 - strike, 0.0) : std::max(strike - st1, 0.0);
        payoff_sum += payoff1;
        ++counted;

        if (antithetic) {
            const double log_s2 = std::log(spot) + drift - vol_t * z + jump_sum;
            const double st2 = std::exp(log_s2);
            const double payoff2 = is_call ? std::max(st2 - strike, 0.0) : std::max(strike - st2, 0.0);
            payoff_sum += payoff2;
            ++counted;
        }
    }

    return std::exp(-rate * maturity) * payoff_sum / static_cast<double>(counted);
}

std::vector<double> merton_terminal_spots(
    double spot,
    double maturity,
    double rate,
    double dividend,
    double sigma,
    double lambda,
    double mu_j,
    double sigma_j,
    int paths,
    std::uint64_t seed
) {
    std::vector<double> spots;
    spots.reserve(static_cast<std::size_t>(std::max(0, paths)));
    if (paths <= 0) {
        return spots;
    }

    std::mt19937_64 rng(seed);
    std::normal_distribution<double> normal(0.0, 1.0);
    std::poisson_distribution<int> poisson(lambda * maturity);

    const double kappa = std::exp(mu_j + 0.5 * sigma_j * sigma_j) - 1.0;
    const double drift = (rate - dividend - lambda * kappa - 0.5 * sigma * sigma) * maturity;
    const double vol_t = sigma * std::sqrt(maturity);

    for (int i = 0; i < paths; ++i) {
        const double z = normal(rng);
        const int n_jump = poisson(rng);
        double jump_sum = 0.0;
        for (int j = 0; j < n_jump; ++j) {
            jump_sum += mu_j + sigma_j * normal(rng);
        }
        spots.push_back(std::exp(std::log(spot) + drift + vol_t * z + jump_sum));
    }
    return spots;
}

}  // namespace qe
