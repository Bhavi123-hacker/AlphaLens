# AlphaLens — XAI & Failure Diagnosis Methodology

**Report Date:** 2026-12-09 (17:29 IST)

## 1. Zero-Lookahead Feature Preservation
All inference explanations are computed strictly from point-in-time feature vectors indexed by `(instrument_key, signal_session)` via `extract_features_and_targets(histories)`. Mutating future prices (`t > signal_session`) has zero effect on `features`, `baseline_vec`, or local attributions.

## 2. Mathematical Formulations
1. **Standardized Linear Attribution (`Pipeline(StandardScaler, Ridge/LR)`):**
   $$\phi_j(x) = w_j \cdot \frac{x_j - \mu_j}{\sigma_j}, \quad \hat{y}(x) = b + \sum_{j=1}^{12} \phi_j(x)$$
2. **Cross-Sectional Median Baseline Occlusion (`HistGB` / `RandomForest`):**
   $$\phi_j(x) = f(x) - f(x_{-j \leftarrow \text{median}_S(X_{\cdot, j})})$$
   where $\text{median}_S$ is computed strictly across the signal session $S$ cross-section.
3. **Wilson Score 95% Confidence Interval for Failure Rates:**
   $$\text{CI}_{95\%} = \frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}, \quad z = 1.96$$
   with explicit `sufficient_sample = (n >= 5)` guard.
