#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <random>
#include <stdexcept>
#include <vector>

namespace qe {
namespace {

std::vector<double> build_non_uniform_strikes(double k_min, double k_max, int n, double clustering) {
    if (n < 3) {
        throw std::invalid_argument("n must be >= 3");
    }
    std::vector<double> strikes(static_cast<std::size_t>(n));
    const double mid = 0.5 * (k_min + k_max);
    const double half = 0.5 * (k_max - k_min);
    for (int i = 0; i < n; ++i) {
        const double x = -1.0 + 2.0 * static_cast<double>(i) / static_cast<double>(n - 1);
        const double y = std::sinh(clustering * x) / std::sinh(clustering);
        strikes[static_cast<std::size_t>(i)] = mid + half * y;
    }
    strikes.front() = k_min;
    strikes.back() = k_max;
    return strikes;
}

double bilinear_local_vol(
    double k,
    double t,
    const std::vector<double>& strikes,
    const std::vector<double>& times,
    const std::vector<double>& lv_flat
) {
    if (strikes.empty() || times.empty()) {
        return 0.2;
    }
    const std::size_t n_k = strikes.size();
    const std::size_t n_t = times.size();
    if (lv_flat.size() != n_k * n_t) {
        throw std::invalid_argument("lv_flat size must equal times.size() * strikes.size()");
    }

    const double kc = std::clamp(k, strikes.front(), strikes.back());
    const double tc = std::clamp(t, times.front(), times.back());

    auto it_k = std::upper_bound(strikes.begin(), strikes.end(), kc);
    auto it_t = std::upper_bound(times.begin(), times.end(), tc);

    std::size_t k1 = it_k == strikes.begin() ? 0 : static_cast<std::size_t>((it_k - strikes.begin()) - 1);
    std::size_t k2 = std::min(k1 + 1, n_k - 1);
    std::size_t t1 = it_t == times.begin() ? 0 : static_cast<std::size_t>((it_t - times.begin()) - 1);
    std::size_t t2 = std::min(t1 + 1, n_t - 1);

    const double dk = std::max(strikes[k2] - strikes[k1], 1e-12);
    const double dt = std::max(times[t2] - times[t1], 1e-12);
    const double wk = (kc - strikes[k1]) / dk;
    const double wt = (tc - times[t1]) / dt;

    const auto idx = [n_k](std::size_t ti, std::size_t ki) { return ti * n_k + ki; };

    const double v11 = lv_flat[idx(t1, k1)];
    const double v12 = lv_flat[idx(t1, k2)];
    const double v21 = lv_flat[idx(t2, k1)];
    const double v22 = lv_flat[idx(t2, k2)];

    const double v1 = v11 * (1.0 - wk) + v12 * wk;
    const double v2 = v21 * (1.0 - wk) + v22 * wk;
    return std::clamp(v1 * (1.0 - wt) + v2 * wt, 1e-4, 5.0);
}

void thomas_solve(
    std::vector<double>& lower,
    std::vector<double>& diag,
    std::vector<double>& upper,
    std::vector<double>& rhs
) {
    const std::size_t n = diag.size();
    for (std::size_t i = 1; i < n; ++i) {
        const double m = lower[i - 1] / diag[i - 1];
        diag[i] -= m * upper[i - 1];
        rhs[i] -= m * rhs[i - 1];
    }
    rhs[n - 1] /= diag[n - 1];
    for (std::size_t ii = n - 1; ii-- > 0;) {
        rhs[ii] = (rhs[ii] - upper[ii] * rhs[ii + 1]) / diag[ii];
    }
}

}  // namespace

std::vector<double> dupire_price_surface_cn(
    double spot,
    double maturity,
    double rate,
    double dividend,
    double strike_min,
    double strike_max,
    int strike_steps,
    int time_steps,
    const std::vector<double>& lv_strikes,
    const std::vector<double>& lv_times,
    const std::vector<double>& lv_flat,
    bool is_call,
    double clustering
) {
    if (maturity <= 0.0 || strike_steps < 3 || time_steps < 1) {
        return {};
    }

    std::vector<double> k_grid = build_non_uniform_strikes(strike_min, strike_max, strike_steps, clustering);
    std::vector<double> current(static_cast<std::size_t>(strike_steps));
    std::vector<double> next(static_cast<std::size_t>(strike_steps));

    for (int i = 0; i < strike_steps; ++i) {
        const double k = k_grid[static_cast<std::size_t>(i)];
        current[static_cast<std::size_t>(i)] = is_call ? std::max(spot - k, 0.0) : std::max(k - spot, 0.0);
    }

    const double dt = maturity / static_cast<double>(time_steps);

    for (int n = 0; n < time_steps; ++n) {
        const double t_old = n * dt;
        const double t_new = (n + 1) * dt;

        const double left_old = is_call ? spot * std::exp(-dividend * t_old) : 0.0;
        const double right_old = is_call ? 0.0 : strike_max * std::exp(-rate * t_old);
        const double left_new = is_call ? spot * std::exp(-dividend * t_new) : 0.0;
        const double right_new = is_call ? 0.0 : strike_max * std::exp(-rate * t_new);

        current.front() = left_old;
        current.back() = right_old;

        const int n_int = strike_steps - 2;
        std::vector<double> lower(static_cast<std::size_t>(n_int - 1), 0.0);
        std::vector<double> diag(static_cast<std::size_t>(n_int), 1.0);
        std::vector<double> upper(static_cast<std::size_t>(n_int - 1), 0.0);
        std::vector<double> rhs(static_cast<std::size_t>(n_int), 0.0);

        for (int i = 1; i < strike_steps - 1; ++i) {
            const std::size_t im = static_cast<std::size_t>(i - 1);
            const std::size_t ii = static_cast<std::size_t>(i);
            const std::size_t ip = static_cast<std::size_t>(i + 1);

            const double hm = k_grid[ii] - k_grid[im];
            const double hp = k_grid[ip] - k_grid[ii];

            const double d1_m = -hp / (hm * (hm + hp));
            const double d1_0 = (hp - hm) / (hm * hp);
            const double d1_p = hm / (hp * (hm + hp));

            const double d2_m = 2.0 / (hm * (hm + hp));
            const double d2_0 = -2.0 / (hm * hp);
            const double d2_p = 2.0 / (hp * (hm + hp));

            const double sigma = bilinear_local_vol(k_grid[ii], t_new, lv_strikes, lv_times, lv_flat);
            const double alpha = 0.5 * sigma * sigma * k_grid[ii] * k_grid[ii];
            const double beta = -(rate - dividend) * k_grid[ii];
            const double gamma = -dividend;

            const double a = alpha * d2_m + beta * d1_m;
            const double b = alpha * d2_0 + beta * d1_0 + gamma;
            const double c = alpha * d2_p + beta * d1_p;

            const int j = i - 1;
            if (j > 0) {
                lower[static_cast<std::size_t>(j - 1)] = -0.5 * dt * a;
            }
            diag[static_cast<std::size_t>(j)] = 1.0 - 0.5 * dt * b;
            if (j < n_int - 1) {
                upper[static_cast<std::size_t>(j)] = -0.5 * dt * c;
            }

            double rhs_j =
                (1.0 + 0.5 * dt * b) * current[ii] +
                0.5 * dt * a * current[im] +
                0.5 * dt * c * current[ip];

            if (i == 1) {
                rhs_j += 0.5 * dt * a * left_new;
            }
            if (i == strike_steps - 2) {
                rhs_j += 0.5 * dt * c * right_new;
            }
            rhs[static_cast<std::size_t>(j)] = rhs_j;
        }

        thomas_solve(lower, diag, upper, rhs);

        next.front() = left_new;
        next.back() = right_new;
        for (int j = 0; j < n_int; ++j) {
            next[static_cast<std::size_t>(j + 1)] = rhs[static_cast<std::size_t>(j)];
        }
        current.swap(next);
    }

    return current;
}

double dupire_price_cn(
    double spot,
    double strike,
    double maturity,
    double rate,
    double dividend,
    double strike_min,
    double strike_max,
    int strike_steps,
    int time_steps,
    const std::vector<double>& lv_strikes,
    const std::vector<double>& lv_times,
    const std::vector<double>& lv_flat,
    bool is_call,
    double clustering
) {
    auto prices = dupire_price_surface_cn(
        spot,
        maturity,
        rate,
        dividend,
        strike_min,
        strike_max,
        strike_steps,
        time_steps,
        lv_strikes,
        lv_times,
        lv_flat,
        is_call,
        clustering
    );
    if (prices.empty()) {
        return std::max(is_call ? spot - strike : strike - spot, 0.0);
    }

    auto k_grid = build_non_uniform_strikes(strike_min, strike_max, strike_steps, clustering);
    if (strike <= k_grid.front()) {
        return prices.front();
    }
    if (strike >= k_grid.back()) {
        return prices.back();
    }

    auto it = std::upper_bound(k_grid.begin(), k_grid.end(), strike);
    const std::size_t idx1 = static_cast<std::size_t>((it - k_grid.begin()) - 1);
    const std::size_t idx2 = idx1 + 1;
    const double w = (strike - k_grid[idx1]) / (k_grid[idx2] - k_grid[idx1]);
    return prices[idx1] * (1.0 - w) + prices[idx2] * w;
}

double local_vol_monte_carlo_price(
    double spot,
    double strike,
    double maturity,
    double rate,
    double dividend,
    const std::vector<double>& lv_strikes,
    const std::vector<double>& lv_times,
    const std::vector<double>& lv_flat,
    int time_steps,
    int paths,
    std::uint64_t seed,
    bool antithetic,
    bool is_call
) {
    if (maturity <= 0.0 || paths <= 0 || time_steps < 1) {
        return std::max(is_call ? spot - strike : strike - spot, 0.0);
    }

    std::mt19937_64 rng(seed);
    std::normal_distribution<double> normal(0.0, 1.0);

    const double dt = maturity / static_cast<double>(time_steps);
    const double sqrt_dt = std::sqrt(dt);
    const int base_paths = antithetic ? std::max(1, paths / 2) : paths;

    double payoff_sum = 0.0;
    int counted = 0;

    for (int p = 0; p < base_paths; ++p) {
        double s1 = spot;
        double s2 = spot;

        for (int n = 0; n < time_steps; ++n) {
            const double t = n * dt;
            const double z = normal(rng);

            const double sig1 = bilinear_local_vol(s1, t, lv_strikes, lv_times, lv_flat);
            s1 *= std::exp((rate - dividend - 0.5 * sig1 * sig1) * dt + sig1 * sqrt_dt * z);

            if (antithetic) {
                const double sig2 = bilinear_local_vol(s2, t, lv_strikes, lv_times, lv_flat);
                s2 *= std::exp((rate - dividend - 0.5 * sig2 * sig2) * dt - sig2 * sqrt_dt * z);
            }
        }

        const double p1 = is_call ? std::max(s1 - strike, 0.0) : std::max(strike - s1, 0.0);
        payoff_sum += p1;
        ++counted;

        if (antithetic) {
            const double p2 = is_call ? std::max(s2 - strike, 0.0) : std::max(strike - s2, 0.0);
            payoff_sum += p2;
            ++counted;
        }
    }

    return std::exp(-rate * maturity) * payoff_sum / static_cast<double>(counted);
}

}  // namespace qe
