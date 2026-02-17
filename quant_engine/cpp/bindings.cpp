#include <cstdint>
#include <vector>

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

namespace py = pybind11;

namespace qe {

struct CalibrationResult {
    double lambda;
    double mu_j;
    double sigma_j;
    double rmse;
    int iterations;
};

double black_scholes_price(
    double spot,
    double strike,
    double maturity,
    double rate,
    double dividend,
    double vol,
    bool is_call
);

std::vector<double> black_scholes_price_batch(
    double spot,
    const std::vector<double>& strikes,
    const std::vector<double>& maturities,
    double rate,
    double dividend,
    const std::vector<double>& vols,
    bool is_call
);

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
);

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
);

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
);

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
);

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
);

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
);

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
);

}  // namespace qe

PYBIND11_MODULE(quant_pricers, m) {
    m.doc() = "Hybrid C++ pricing engines for equity options";

    py::class_<qe::CalibrationResult>(m, "CalibrationResult")
        .def_readonly("lambda_", &qe::CalibrationResult::lambda)
        .def_readonly("mu_j", &qe::CalibrationResult::mu_j)
        .def_readonly("sigma_j", &qe::CalibrationResult::sigma_j)
        .def_readonly("rmse", &qe::CalibrationResult::rmse)
        .def_readonly("iterations", &qe::CalibrationResult::iterations);

    m.def(
        "black_scholes_price",
        &qe::black_scholes_price,
        py::arg("spot"),
        py::arg("strike"),
        py::arg("maturity"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("vol"),
        py::arg("is_call") = true
    );

    m.def(
        "black_scholes_price_batch",
        &qe::black_scholes_price_batch,
        py::arg("spot"),
        py::arg("strikes"),
        py::arg("maturities"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("vols"),
        py::arg("is_call") = true
    );

    m.def(
        "merton_price_series",
        &qe::merton_price_series,
        py::arg("spot"),
        py::arg("strike"),
        py::arg("maturity"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("sigma"),
        py::arg("lambda_"),
        py::arg("mu_j"),
        py::arg("sigma_j"),
        py::arg("is_call") = true,
        py::arg("max_terms") = 50
    );

    m.def(
        "merton_price_series_batch",
        &qe::merton_price_series_batch,
        py::arg("spot"),
        py::arg("strikes"),
        py::arg("maturities"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("sigma"),
        py::arg("lambda_"),
        py::arg("mu_j"),
        py::arg("sigma_j"),
        py::arg("is_call") = true,
        py::arg("max_terms") = 50
    );

    m.def(
        "merton_price_monte_carlo",
        &qe::merton_price_monte_carlo,
        py::arg("spot"),
        py::arg("strike"),
        py::arg("maturity"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("sigma"),
        py::arg("lambda_"),
        py::arg("mu_j"),
        py::arg("sigma_j"),
        py::arg("is_call") = true,
        py::arg("paths") = 50000,
        py::arg("seed") = 42,
        py::arg("antithetic") = true
    );

    m.def(
        "merton_terminal_spots",
        &qe::merton_terminal_spots,
        py::arg("spot"),
        py::arg("maturity"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("sigma"),
        py::arg("lambda_"),
        py::arg("mu_j"),
        py::arg("sigma_j"),
        py::arg("paths") = 10000,
        py::arg("seed") = 42
    );

    m.def(
        "dupire_price_cn",
        &qe::dupire_price_cn,
        py::arg("spot"),
        py::arg("strike"),
        py::arg("maturity"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("strike_min"),
        py::arg("strike_max"),
        py::arg("strike_steps"),
        py::arg("time_steps"),
        py::arg("lv_strikes"),
        py::arg("lv_times"),
        py::arg("lv_flat"),
        py::arg("is_call") = true,
        py::arg("clustering") = 2.0
    );

    m.def(
        "dupire_price_surface_cn",
        &qe::dupire_price_surface_cn,
        py::arg("spot"),
        py::arg("maturity"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("strike_min"),
        py::arg("strike_max"),
        py::arg("strike_steps"),
        py::arg("time_steps"),
        py::arg("lv_strikes"),
        py::arg("lv_times"),
        py::arg("lv_flat"),
        py::arg("is_call") = true,
        py::arg("clustering") = 2.0
    );

    m.def(
        "local_vol_monte_carlo_price",
        &qe::local_vol_monte_carlo_price,
        py::arg("spot"),
        py::arg("strike"),
        py::arg("maturity"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("lv_strikes"),
        py::arg("lv_times"),
        py::arg("lv_flat"),
        py::arg("time_steps") = 150,
        py::arg("paths") = 30000,
        py::arg("seed") = 42,
        py::arg("antithetic") = true,
        py::arg("is_call") = true
    );

    m.def(
        "calibrate_merton_nls",
        &qe::calibrate_merton_nls,
        py::arg("spot"),
        py::arg("strikes"),
        py::arg("maturities"),
        py::arg("market_prices"),
        py::arg("rate"),
        py::arg("dividend"),
        py::arg("sigma"),
        py::arg("lambda0") = 0.4,
        py::arg("mu_j0") = -0.05,
        py::arg("sigma_j0") = 0.2,
        py::arg("max_iter") = 40,
        py::arg("max_terms") = 40
    );
}
