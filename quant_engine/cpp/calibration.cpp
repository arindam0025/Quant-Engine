#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <stdexcept>
#include <vector>

namespace qe {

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
);

struct CalibrationResult {
    double lambda;
    double mu_j;
    double sigma_j;
    double rmse;
    int iterations;
};

namespace {

std::array<double, 3> solve_3x3(std::array<std::array<double, 3>, 3> a, std::array<double, 3> b) {
    for (int i = 0; i < 3; ++i) {
        int pivot = i;
        for (int r = i + 1; r < 3; ++r) {
            if (std::fabs(a[r][i]) > std::fabs(a[pivot][i])) {
                pivot = r;
            }
        }
        if (pivot != i) {
            std::swap(a[pivot], a[i]);
            std::swap(b[pivot], b[i]);
        }

        const double diag = (std::fabs(a[i][i]) < 1e-12) ? (a[i][i] >= 0.0 ? 1e-12 : -1e-12) : a[i][i];
        for (int c = i; c < 3; ++c) {
            a[i][c] /= diag;
        }
        b[i] /= diag;

        for (int r = 0; r < 3; ++r) {
            if (r == i) {
                continue;
            }
            const double f = a[r][i];
            for (int c = i; c < 3; ++c) {
                a[r][c] -= f * a[i][c];
            }
            b[r] -= f * b[i];
        }
    }
    return b;
}

double compute_rmse(const std::vector<double>& residuals) {
    double ss = 0.0;
    for (double r : residuals) {
        ss += r * r;
    }
    return std::sqrt(ss / static_cast<double>(std::max<std::size_t>(1, residuals.size())));
}

}  // namespace

CalibrationResult calibrate_merton_nls(
    double spot,
    const std::vector<double>& strikes,
    const std::vector<double>& maturities,
    const std::vector<double>& market_prices,
    double rate,
    double dividend,
    double sigma,
    double lambda0,
    double mu_j0,
    double sigma_j0,
    int max_iter,
    int max_terms
) {
    const std::size_t n = strikes.size();
    if (n == 0 || maturities.size() != n || market_prices.size() != n) {
        throw std::invalid_argument("Input vectors must be non-empty and have equal lengths.");
    }

    const double lambda_min = 1e-6;
    const double lambda_max = 2.5;
    const double mu_j_min = -0.5;
    const double mu_j_max = 0.2;
    const double sigma_j_min = 1e-6;
    const double sigma_j_max = 1.0;

    std::array<double, 3> p{
        std::clamp(lambda0, lambda_min, lambda_max),
        std::clamp(mu_j0, mu_j_min, mu_j_max),
        std::clamp(sigma_j0, sigma_j_min, sigma_j_max),
    };
    double damping = 1e-2;
    std::vector<double> residuals(n, 0.0);

    auto eval_residuals = [&](const std::array<double, 3>& params, std::vector<double>& out) {
        for (std::size_t i = 0; i < n; ++i) {
            const double model = merton_price_series(
                spot,
                strikes[i],
                maturities[i],
                rate,
                dividend,
                sigma,
                params[0],
                params[1],
                params[2],
                true,
                max_terms
            );
            out[i] = model - market_prices[i];
        }
    };

    eval_residuals(p, residuals);
    double best_rmse = compute_rmse(residuals);

    int iter = 0;
    for (; iter < max_iter; ++iter) {
        std::vector<std::array<double, 3>> jac(n);
        const std::array<double, 3> eps{
            std::max(1e-4, 1e-3 * p[0]),
            std::max(1e-4, 1e-3 * std::fabs(p[1]) + 1e-4),
            std::max(1e-4, 1e-3 * p[2]),
        };

        for (int k = 0; k < 3; ++k) {
            auto p_up = p;
            auto p_dn = p;
            p_up[k] += eps[k];
            p_dn[k] -= eps[k];
            p_up[0] = std::clamp(p_up[0], lambda_min, lambda_max);
            p_up[1] = std::clamp(p_up[1], mu_j_min, mu_j_max);
            p_up[2] = std::clamp(p_up[2], sigma_j_min, sigma_j_max);
            p_dn[0] = std::clamp(p_dn[0], lambda_min, lambda_max);
            p_dn[1] = std::clamp(p_dn[1], mu_j_min, mu_j_max);
            p_dn[2] = std::clamp(p_dn[2], sigma_j_min, sigma_j_max);

            std::vector<double> r_up(n), r_dn(n);
            eval_residuals(p_up, r_up);
            eval_residuals(p_dn, r_dn);

            for (std::size_t i = 0; i < n; ++i) {
                jac[i][k] = (r_up[i] - r_dn[i]) / (2.0 * eps[k]);
            }
        }

        std::array<std::array<double, 3>, 3> jtj{};
        std::array<double, 3> jtr{};

        for (std::size_t i = 0; i < n; ++i) {
            for (int r = 0; r < 3; ++r) {
                jtr[r] += jac[i][r] * residuals[i];
                for (int c = 0; c < 3; ++c) {
                    jtj[r][c] += jac[i][r] * jac[i][c];
                }
            }
        }

        for (int d = 0; d < 3; ++d) {
            jtj[d][d] += damping;
        }

        auto rhs = std::array<double, 3>{-jtr[0], -jtr[1], -jtr[2]};
        auto delta = solve_3x3(jtj, rhs);

        std::array<double, 3> candidate{
            std::clamp(p[0] + delta[0], lambda_min, lambda_max),
            std::clamp(p[1] + delta[1], mu_j_min, mu_j_max),
            std::clamp(p[2] + delta[2], sigma_j_min, sigma_j_max),
        };

        std::vector<double> cand_res(n);
        eval_residuals(candidate, cand_res);
        const double cand_rmse = compute_rmse(cand_res);

        if (cand_rmse < best_rmse) {
            p = candidate;
            residuals.swap(cand_res);
            best_rmse = cand_rmse;
            damping *= 0.7;
            if (std::fabs(delta[0]) + std::fabs(delta[1]) + std::fabs(delta[2]) < 1e-6) {
                break;
            }
        } else {
            damping *= 2.0;
        }
    }

    return CalibrationResult{p[0], p[1], p[2], best_rmse, iter + 1};
}

}  // namespace qe
