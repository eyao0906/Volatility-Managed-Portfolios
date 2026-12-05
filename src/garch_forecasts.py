"""Rolling Gaussian GARCH(1,1) monthly aggregate variance forecasts."""

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import jarque_bera
from arch import arch_model
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch


def forecast_garch_month(daily_returns, decision_month, window_observations=1260, horizon=21,
                         tolerance=1e-7, ljung_box_lag=10, arch_lm_lag=5):
    """Fit on daily observations through month-end and forecast next H sessions."""
    decision_month = pd.Period(decision_month, freq="M")
    cutoff = decision_month.to_timestamp("M")
    history = pd.to_numeric(daily_returns.loc[daily_returns.index <= cutoff], errors="coerce").dropna().tail(window_observations)
    if len(history) < window_observations:
        return {"decision_month": str(decision_month), "forecast_month": str(decision_month + 1),
                "forecast_variance_21d": np.nan, "n_daily_fit": len(history), "convergence_flag": np.nan,
                "status": "insufficient_rolling_window"}
    scaled = history * 100
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            fitted = arch_model(scaled, mean="Constant", vol="GARCH", p=1, q=1,
                                dist="normal", rescale=False).fit(disp="off", show_warning=False,
                                                                   tol=tolerance, options={"maxiter": 2000})
        forecast = fitted.forecast(horizon=horizon, method="analytic", reindex=False)
        variance_percent_squared = float(forecast.variance.iloc[-1].sum())
        convergence = int(fitted.convergence_flag)
        parameters = fitted.params
        persistence = float(parameters.get("alpha[1]", np.nan) + parameters.get("beta[1]", np.nan))
        status = "converged" if convergence == 0 and persistence < 1 else (
            "nonstationary_excluded" if convergence == 0 else "nonconverged_excluded")
        if caught and convergence == 0:
            status = f"{status}_with_warning"
        standardized_residuals = pd.Series(fitted.std_resid).replace([np.inf, -np.inf], np.nan).dropna()
        effective_ljung_box_lag = min(ljung_box_lag, max(1, len(standardized_residuals) // 5))
        effective_arch_lm_lag = min(arch_lm_lag, max(1, len(standardized_residuals) // 10))
        residual_ljung_box_p = float(acorr_ljungbox(standardized_residuals, lags=[effective_ljung_box_lag], return_df=True).lb_pvalue.iloc[-1])
        squared_ljung_box_p = float(acorr_ljungbox(standardized_residuals**2, lags=[effective_ljung_box_lag], return_df=True).lb_pvalue.iloc[-1])
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FutureWarning, module="statsmodels.stats.diagnostic")
            arch_lm_p = float(het_arch(standardized_residuals, nlags=effective_arch_lm_lag)[1])
        jarque_bera_p = float(jarque_bera(standardized_residuals).pvalue)
        return {
            "decision_month": str(decision_month), "forecast_month": str(decision_month + 1),
            "forecast_variance_21d": variance_percent_squared / 10_000,
            "n_daily_fit": len(history), "convergence_flag": convergence, "status": status,
            "mu_percent_daily": float(parameters.get("mu", np.nan)),
            "omega_percent_squared": float(parameters.get("omega", np.nan)),
            "alpha1": float(parameters.get("alpha[1]", np.nan)),
            "beta1": float(parameters.get("beta[1]", np.nan)),
            "persistence": persistence,
            "loglikelihood": float(fitted.loglikelihood),
            "optimizer_message": str(fitted.optimization_result.message),
            "last_residual_percent": float(fitted.resid.iloc[-1]),
            "last_conditional_variance_percent_squared": float(fitted.conditional_volatility.iloc[-1] ** 2),
            "standardized_residual_ljung_box_lag": effective_ljung_box_lag,
            "standardized_residual_ljung_box_p": residual_ljung_box_p,
            "squared_standardized_residual_ljung_box_p": squared_ljung_box_p,
            "standardized_residual_arch_lm_lag": effective_arch_lm_lag,
            "standardized_residual_arch_lm_p": arch_lm_p,
            "standardized_residual_jarque_bera_p": jarque_bera_p,
        }
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        return {"decision_month": str(decision_month), "forecast_month": str(decision_month + 1),
                "forecast_variance_21d": np.nan, "n_daily_fit": len(history), "convergence_flag": np.nan,
                "status": f"fit_error:{type(error).__name__}:{error}"}


def rolling_garch_forecasts(daily_returns, decision_months, window_observations=1260, horizon=21, tolerance=1e-7,
                            ljung_box_lag=10, arch_lm_lag=5):
    return pd.DataFrame([forecast_garch_month(daily_returns, month, window_observations, horizon,
                                              tolerance, ljung_box_lag, arch_lm_lag)
                         for month in decision_months])


def forecast_ar1_log_variance(variance_21d, decision_month, lookback_months=120):
    """Forecast log variance with an AR(1) and lognormal residual bias correction."""
    decision_month = pd.Period(decision_month, freq="M")
    history = variance_21d.loc[:decision_month].dropna().tail(lookback_months)
    history = history[history > 0]
    if len(history) < 24:
        return {"decision_month": str(decision_month), "forecast_month": str(decision_month + 1),
                "forecast_variance_21d": np.nan, "status": "insufficient_ar1_history"}
    logs = np.log(history.to_numpy(dtype=float))
    model = sm.OLS(logs[1:], sm.add_constant(logs[:-1])).fit()
    predicted_log = float(model.params[0] + model.params[1] * logs[-1])
    variance_forecast = float(np.exp(predicted_log + model.mse_resid / 2))
    return {"decision_month": str(decision_month), "forecast_month": str(decision_month + 1),
            "forecast_variance_21d": variance_forecast, "status": "forecasted",
            "ar1_intercept": float(model.params[0]), "ar1_phi": float(model.params[1]),
            "log_residual_variance": float(model.mse_resid), "bias_correction": "exp(mu + residual_variance / 2)"}