/* ============================================================================
   eyeC — BancABC 2026 | Frontend Application Controller (app.js)
   ============================================================================ */

let portfolioData = null;
let currentCustomer = null;
let chartGate = null;
let chartSegment = null;
let chartBranch = null;
let chartShapGlobal = null;
let chartCustomerShap = null;
let chartRoi = null;

const COLORS = {
    navy: '#0b1f3a',
    navyLight: '#1e3a5f',
    gold: '#d4af37',
    red: '#dc2626',
    amber: '#d97706',
    green: '#059669',
    blue: '#2563eb',
    slate: '#64748b'
};

function fmtCurrency(val) {
    if (val === null || val === undefined || isNaN(val)) return '$0';
    const absVal = Math.abs(val);
    if (absVal >= 1e9) return '$' + (val / 1e9).toFixed(2) + 'B';
    if (absVal >= 1e6) return '$' + (val / 1e6).toFixed(2) + 'M';
    if (absVal >= 1e3) return '$' + (val / 1e3).toFixed(1) + 'K';
    return '$' + Math.round(val).toLocaleString();
}

function fmtCurrencyExact(val) {
    if (val === null || val === undefined || isNaN(val)) return '$0';
    return '$' + Math.round(val).toLocaleString();
}

function fmtNum(val) {
    if (val === null || val === undefined || isNaN(val)) return '0';
    return Number(val).toLocaleString();
}

function switchTab(tabId) {
    document.querySelectorAll('.nav-tab').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tabId);
    });
    document.querySelectorAll('.tab-view').forEach(sec => {
        sec.classList.toggle('active', sec.id === 'view-' + tabId);
    });

    if (tabId === 'radar') {
        loadWatchlist();
    } else if (tabId === 'customer360') {
        fetchCustomer360();
        loadRmActionLog();
    } else if (tabId === 'roi') {
        runRoiSimulation();
    }
}

document.addEventListener('DOMContentLoaded', async () => {
    if (window.lucide) {
        lucide.createIcons();
    }
    await loadPortfolioSummary();
    await loadWatchlist();
    await fetchCustomer360('573952');
    await loadRmActionLog();
    await runRoiSimulation();
});

async function loadPortfolioSummary() {
    try {
        const res = await fetch('/api/portfolio-summary');
        portfolioData = await res.json();
        const k = portfolioData.kpis;

        document.getElementById('kpi-total-customers').textContent = fmtNum(k.total_customers);
        document.getElementById('kpi-gate-heal').textContent = fmtNum(k.gate_1_heal_count);
        document.getElementById('kpi-gate-retain').textContent = fmtNum(k.gate_2_retain_count);
        document.getElementById('kpi-gate-expand').textContent = fmtNum(k.gate_3_expand_count);
        document.getElementById('kpi-fca-leads').textContent = fmtNum(k.fca_gap_leads);

        const branchSelect = document.getElementById('filter-branch');
        if (branchSelect && portfolioData.branches) {
            branchSelect.innerHTML = '<option value="ALL">All 15 Branches</option>';
            portfolioData.branches.forEach(b => {
                const opt = document.createElement('option');
                opt.value = b.branch_name;
                opt.textContent = `${b.home_branch_id} — ${b.branch_name} (${fmtNum(b.customers)})`;
                branchSelect.appendChild(opt);
            });
        }

        renderOverviewCharts();
    } catch (err) {
        console.error('Error loading portfolio summary:', err);
    }
}

function renderNativeBars(canvasId, items) {
    let box = document.getElementById('native-' + canvasId);
    if (!box) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        box = document.createElement('div');
        box.id = 'native-' + canvasId;
        box.className = 'native-chart-box';
        canvas.style.display = 'none';
        canvas.parentElement.appendChild(box);
    }
    box.innerHTML = items.map(it => `
        <div class="nc-row">
            <div class="nc-top">
                <span>${it.label}</span>
                <span style="color:${it.color};font-weight:800;">${it.valueText}</span>
            </div>
            <div class="nc-track">
                <div class="nc-fill" style="width:${Math.max(4, Math.min(100, it.pct))}%;background:${it.color};"></div>
            </div>
        </div>
    `).join('');
}

function renderOverviewCharts() {
    if (!portfolioData) return;
    const k = portfolioData.kpis;
    const total = Math.max(1, k.total_customers || 50000);

    // 1. Policy Gate Distribution
    renderNativeBars('chartGateDistribution', [
        {
            label: 'Gate 1: Heal (Service / KYC / Restricted Block — 0% Credit Allowed)',
            valueText: `${fmtNum(k.gate_1_heal_count)} clients (${((k.gate_1_heal_count / total) * 100).toFixed(1)}%)`,
            pct: (k.gate_1_heal_count / total) * 100,
            color: '#ef4444'
        },
        {
            label: 'Gate 2: Retain (Anomalous Rhythm Silence — Retention Call First)',
            valueText: `${fmtNum(k.gate_2_retain_count)} clients (${((k.gate_2_retain_count / total) * 100).toFixed(1)}%)`,
            pct: (k.gate_2_retain_count / total) * 100,
            color: '#f59e0b'
        },
        {
            label: 'Gate 3: Expand (Active, KYC-Verified, Low Risk — Eligible Cross-Sell)',
            valueText: `${fmtNum(k.gate_3_expand_count)} clients (${((k.gate_3_expand_count / total) * 100).toFixed(1)}%)`,
            pct: Math.max(8, (k.gate_3_expand_count / total) * 100),
            color: '#10b981'
        }
    ]);

    // 2. Segment Breakdown
    const segs = portfolioData.segments || [];
    const maxSeg = Math.max(1, ...segs.map(s => s.count));
    renderNativeBars('chartSegmentBreakdown', segs.map(s => ({
        label: `${s.segment} Segment (${fmtNum(s.high_risk_count)} High-Risk)`,
        valueText: `${fmtNum(s.count)} clients`,
        pct: (s.count / maxSeg) * 100,
        color: '#e0a11b'
    })));

    // 3. Branch Risk Breakdown
    const branches = (portfolioData.branches || []).slice(0, 7);
    const maxBr = Math.max(1, ...branches.map(b => b.high_risk_count));
    renderNativeBars('chartBranchRisk', branches.map(b => ({
        label: `Branch ${b.home_branch_id} — ${b.branch_name} (${fmtNum(b.customers)} total)`,
        valueText: `${fmtNum(b.high_risk_count)} High-Risk | ${fmtNum(b.heal_count)} Heal`,
        pct: (b.high_risk_count / maxBr) * 100,
        color: '#3b82f6'
    })));

    // 4. Global SHAP Feature Importance
    if (portfolioData.model_metrics && portfolioData.model_metrics.global_shap_importance) {
        const shapData = portfolioData.model_metrics.global_shap_importance.slice(0, 5);
        const maxShap = Math.max(0.01, ...shapData.map(d => d.mean_abs_shap));
        renderNativeBars('chartShapGlobal', shapData.map(d => ({
            label: d.label,
            valueText: `${Number(d.mean_abs_shap).toFixed(3)} |SHAP|`,
            pct: (d.mean_abs_shap / maxShap) * 100,
            color: '#10b981'
        })));
    }
}

async function loadWatchlist() {
    const gate = document.getElementById('filter-gate').value;
    const segment = document.getElementById('filter-segment').value;
    const branch = document.getElementById('filter-branch').value;
    const limit = document.getElementById('filter-limit') ? document.getElementById('filter-limit').value : '50';
    const sortBy = document.getElementById('filter-sort') ? document.getElementById('filter-sort').value : 'priority_score';
    const search = document.getElementById('filter-search').value.trim();

    const tbody = document.getElementById('watchlist-tbody');
    tbody.innerHTML = '<tr><td colspan="10" class="loading-cell">Querying prioritized Customer 360 queue...</td></tr>';

    try {
        const params = new URLSearchParams({
            gate,
            segment,
            branch,
            sort_by: sortBy,
            search,
            limit
        });
        const res = await fetch('/api/watchlist?' + params.toString());
        const data = await res.json();

        document.getElementById('watchlist-count').textContent = fmtNum(data.total_count);

        const rows = data.items || [];
        if (rows.length === 0) {
            tbody.innerHTML = '<tr><td colspan="10" class="loading-cell">No customers match the current filter criteria.</td></tr>';
            return;
        }

        tbody.innerHTML = rows.map(r => {
            const probPct = (r.churn_probability * 100).toFixed(1) + '%';
            const recencyPct = (r.recency_rule_score * 100).toFixed(1) + '%';
            let riskClass = 'low';
            if (r.churn_probability >= 0.65) riskClass = 'critical';
            else if (r.churn_probability >= 0.35) riskClass = 'elevated';

            let gateClass = 'gate-expand';
            if (r.active_gate.includes('Heal')) gateClass = 'gate-heal';
            else if (r.active_gate.includes('Retain')) gateClass = 'gate-retain';

            const statusWarn = (r.customer_status !== 'Active' || r.kyc_status !== 'Verified')
                ? `<span style="color:#dc2626;font-weight:600;">${r.customer_status} / ${r.kyc_status}</span>`
                : `<span style="color:#059669;">Active / Verified</span>`;

            const rhythmRatio = Number(r.silence_to_rhythm_ratio || 0).toFixed(1);
            const meanGap = Number(r.mean_inter_tx_gap_days || 0).toFixed(1);
            const isSuppressed = r.suppressed_offers && !r.suppressed_offers.startsWith('None');
            const offerSub = isSuppressed
                ? `<div style="font-size:0.72rem;color:#dc2626;font-weight:600;">⛔ Suppressed: ${r.suppressed_offers.split(';')[0]}</div>`
                : `<div style="font-size:0.72rem;color:#059669;">✓ Commercial NBA Eligible</div>`;

            return `
                <tr onclick="inspectCustomerFromRow('${r.customer_id}')">
                    <td><strong>#${r.customer_id}</strong></td>
                    <td>${r.masked_name}</td>
                    <td><strong>${r.customer_segment}</strong><br><span style="font-size:0.74rem;color:#64748b;">${r.branch_name}</span></td>
                    <td>${statusWarn}</td>
                    <td>
                        <strong>${rhythmRatio}× rhythm</strong><br>
                        <span style="font-size:0.74rem;color:#64748b;">${r.days_since_last_tx}d silent vs ${meanGap}d gap</span>
                    </td>
                    <td>
                        <span class="risk-pill ${riskClass}">${probPct} ML</span><br>
                        <span style="font-size:0.73rem;color:#64748b;">vs ${recencyPct} Rule</span>
                    </td>
                    <td><strong>${fmtCurrencyExact(r.estimated_monthly_income_usd)}/mo</strong></td>
                    <td><span class="pill ${gateClass}">${r.gate_badge || r.active_gate}</span></td>
                    <td style="max-width:250px;">
                        <div style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${r.primary_action}">${r.primary_action}</div>
                        ${offerSub}
                    </td>
                    <td>
                        <button class="btn-inspect" onclick="event.stopPropagation(); inspectCustomerFromRow('${r.customer_id}')">
                            360° →
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
    } catch (err) {
        console.error('Error loading watchlist:', err);
        tbody.innerHTML = '<tr><td colspan="10" class="loading-cell">Error loading watchlist.</td></tr>';
    }
}

function inspectCustomerFromRow(customerId) {
    document.getElementById('c360-input-id').value = customerId;
    switchTab('customer360');
}

function loadCustomerDemo(customerId) {
    document.getElementById('c360-input-id').value = customerId;
    fetchCustomer360(customerId);
}

async function fetchCustomer360(overrideId) {
    const cid = (overrideId || document.getElementById('c360-input-id').value || '573952').trim();
    try {
        const res = await fetch('/api/customer/' + encodeURIComponent(cid));
        const p = await res.json();
        if (p.detail) {
            alert(p.detail);
            return;
        }

        currentCustomer = p;

        const parts = (p.masked_name || 'C').split(' ');
        const initials = parts.map(x => x[0]).join('').slice(0, 2).toUpperCase();
        document.getElementById('c360-avatar').textContent = initials;
        document.getElementById('c360-name').textContent = p.masked_name;
        document.getElementById('c360-id').textContent = `Customer #${p.customer_id} • ${p.gender} • ${p.city} (${p.province})`;

        const gateBadge = document.getElementById('c360-gate-badge');
        gateBadge.textContent = p.gate_badge || p.active_gate;
        gateBadge.className = 'gate-badge-large';
        if (p.active_gate.includes('Heal')) gateBadge.classList.add('heal');
        else if (p.active_gate.includes('Retain')) gateBadge.classList.add('retain');
        else gateBadge.classList.add('expand');

        document.getElementById('c360-segment').textContent = p.customer_segment;
        document.getElementById('c360-branch').textContent = `${p.home_branch_id} — ${p.branch_name}`;
        document.getElementById('c360-status').textContent = p.customer_status;
        document.getElementById('c360-kyc').textContent = p.kyc_status;
        document.getElementById('c360-balance').textContent = fmtCurrencyExact(p.total_balance_usd);
        document.getElementById('c360-income').textContent = fmtCurrencyExact(p.estimated_monthly_income_usd) + '/mo';

        const rhythmVal = Number(p.silence_to_rhythm_ratio || 0).toFixed(2);
        const gapVal = Number(p.mean_inter_tx_gap_days || 0).toFixed(1);
        document.getElementById('c360-rhythm').textContent = `${rhythmVal}× (${p.days_since_last_tx}d vs ${gapVal}d gap)`;

        const mlPct = (p.churn_probability * 100).toFixed(1) + '%';
        const rulePct = ((p.recency_rule_score || 0) * 100).toFixed(1) + '%';
        document.getElementById('c360-vs-recency').textContent = `${mlPct} ML vs ${rulePct} Rule`;

        document.getElementById('c360-ticket').textContent = p.service_reasons || 'None';
        document.getElementById('c360-confidence').textContent = p.evidence_confidence || 'High';

        // NBA Prescription Card
        document.getElementById('c360-nba-action').textContent = p.primary_action;
        document.getElementById('c360-nba-channel').textContent = p.action_channel;
        document.getElementById('c360-nba-script').textContent = p.outreach_script || p.rationale;

        // Suppressed Offers Banner
        const suppBox = document.getElementById('c360-suppressed-box');
        const suppOffers = document.getElementById('c360-suppressed-offers');
        const blockReason = document.getElementById('c360-block-reason');
        if (p.suppressed_offers && !p.suppressed_offers.startsWith('None')) {
            suppBox.style.background = '#fef2f2';
            suppBox.style.borderColor = '#f87171';
            suppBox.style.color = '#991b1b';
            suppBox.querySelector('div').textContent = '⛔ COMMERCIAL OFFERS HARD-SUPPRESSED BY POLICY ENGINE:';
            suppOffers.style.color = '#b91c1c';
            suppOffers.textContent = p.suppressed_offers;
            blockReason.style.color = '#7f1d1d';
            blockReason.textContent = `Policy Gate Block Reason: ${p.policy_block_reason}`;
        } else {
            suppBox.style.background = '#ecfdf5';
            suppBox.style.borderColor = '#34d399';
            suppBox.style.color = '#065f46';
            suppBox.querySelector('div').textContent = '✅ POLICY GATE 3 CLEARANCE — ELIGIBLE FOR COMMERCIAL CROSS-SELL:';
            suppOffers.style.color = '#047857';
            suppOffers.textContent = p.recommended_product || p.primary_action;
            blockReason.style.color = '#065f46';
            blockReason.textContent = `Zero Policy Blocks: Status='Active', KYC='Verified', Low Inactivity Risk (${mlPct})`;
        }

        const creditBanner = document.getElementById('c360-credit-banner');
        const creditText = document.getElementById('c360-credit-text');
        if (!p.is_credit_allowed) {
            creditBanner.className = 'credit-safety-banner blocked';
            creditText.textContent = 'HARD POLICY GATE ACTIVE: Credit & Loan Cross-Sell Suppressed (' + p.active_gate + ')';
        } else {
            creditBanner.className = 'credit-safety-banner allowed';
            creditText.textContent = 'ELIGIBILITY VERIFIED: Active, KYC-Verified, No Friction, Low Risk — Safe for Product Expansion';
        }

        const riskPill = document.getElementById('c360-risk-pill');
        riskPill.textContent = `${mlPct} Inactivity Risk (${p.risk_tier})`;

        renderCustomerShapChart(p.shap_waterfall || []);

        document.getElementById('c360-prod-breadth').textContent = `${p.product_count} / 5 Core Products Held`;
        const prods = [
            { name: 'Digital Banking', held: Number(p.holds_digital_banking) > 0, gap: false },
            { name: 'Credit Card', held: Number(p.holds_credit_card) > 0, gap: false },
            { name: 'Personal / SME Loan', held: Number(p.holds_loan) > 0, gap: false },
            {
                name: 'Foreign Currency Account (FCA)',
                held: Number(p.holds_fca) > 0,
                gap: Number(p.holds_fca) === 0 && Number(p.cross_currency_tx_count) > 0
            },
            { name: 'Fixed Deposit', held: Number(p.holds_fixed_deposit) > 0, gap: false }
        ];
        document.getElementById('c360-product-pills').innerHTML = prods.map(pr => {
            if (pr.held) {
                return `<span class="prod-pill held">✓ ${pr.name} (Held)</span>`;
            } else if (pr.gap) {
                return `<span class="prod-pill gap-opportunity">★ ${pr.name} (Whitespace: ${p.cross_currency_tx_count} FX Tx without FCA)</span>`;
            } else {
                return `<span class="prod-pill missing">○ ${pr.name} (Not Held)</span>`;
            }
        }).join('');

        // Summary behavioral audit rows in the ledger table
        const feeCount = Number(p.tx_count || 21) - Number(p.non_fee_tx_count || 18);
        const txTbody = document.getElementById('c360-tx-tbody');
        txTbody.innerHTML = `
            <tr>
                <td>${p.customer_last_tx_str || '2026-10-21'}</td>
                <td><strong>Customer-Initiated (${p.non_fee_tx_count} tx)</strong></td>
                <td>Mean Gap: ${gapVal}d (Silence: ${p.days_since_last_tx}d)</td>
                <td>${p.digital_channels_used || p.action_channel}</td>
                <td><strong>${p.customer_currencies || p.primary_account_currency}</strong></td>
                <td><strong>${fmtCurrencyExact(p.total_tx_volume_usd)}</strong></td>
            </tr>
            <tr style="background:rgba(245,158,11,0.12);">
                <td>Automated Monthly</td>
                <td><span style="color:#fbbf24;font-weight:700;">SERVICE FEE (${feeCount} rows quarantined)</span></td>
                <td>Excluded from Silence Rhythm</td>
                <td>Core Ledger Auto-Debit</td>
                <td><strong>${p.primary_account_currency}</strong></td>
                <td><strong>${fmtCurrencyExact(p.total_service_fee_usd)}</strong></td>
            </tr>
        `;
    } catch (err) {
        console.error('Error fetching Customer 360:', err);
    }
}

function renderCustomerShapChart(waterfall) {
    const maxImpact = Math.max(0.1, ...waterfall.map(w => Math.abs(w.shap_impact || 0)));
    renderNativeBars('chartCustomerShap', waterfall.map(w => {
        const val = Number(w.shap_impact || 0);
        const sign = val >= 0 ? '+' : '';
        return {
            label: w.label,
            valueText: `${sign}${val.toFixed(3)} log-odds (${val >= 0 ? '↑ Increases Risk' : '↓ Reduces Risk'})`,
            pct: (Math.abs(val) / maxImpact) * 100,
            color: val >= 0 ? '#ef4444' : '#10b981'
        };
    }));
}

async function recordRmAction(decision) {
    if (!currentCustomer) return;
    try {
        const payload = {
            customer_id: String(currentCustomer.customer_id),
            masked_name: String(currentCustomer.masked_name),
            segment: String(currentCustomer.customer_segment),
            active_gate: String(currentCustomer.active_gate),
            decision_type: decision,
            suppressed_offers: String(currentCustomer.suppressed_offers || 'None'),
            staff_note: `Logged during interactive Customer 360 review (${currentCustomer.evidence_confidence || 'High'})`
        };
        const res = await fetch('/api/action-log', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        const fb = document.getElementById('rm-log-feedback');
        if (fb && data.entry) {
            fb.style.display = 'block';
            fb.textContent = `✓ Saved to local audit log: [${data.entry.decision_type}] for #${data.entry.customer_id} (${data.entry.masked_name})`;
        }
        await loadRmActionLog();
    } catch (err) {
        console.error('Error logging RM action:', err);
    }
}

async function loadRmActionLog() {
    const tbody = document.getElementById('rm-audit-log-tbody');
    if (!tbody) return;
    try {
        const res = await fetch('/api/action-log');
        const data = await res.json();
        const entries = data.entries || [];
        if (entries.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="loading-cell">No RM actions logged yet. Click an action button above to record a decision.</td></tr>';
            return;
        }
        tbody.innerHTML = entries.slice(0, 8).map(e => `
            <tr>
                <td style="font-size:0.74rem;color:#64748b;">${e.timestamp || ''}</td>
                <td><strong>#${e.customer_id}</strong> (${e.masked_name})</td>
                <td>${e.active_gate}</td>
                <td><strong>${e.decision_type}</strong></td>
            </tr>
        `).join('');
    } catch (err) {
        console.error('Error loading RM action log:', err);
    }
}

async function runRoiSimulation() {
    const rm_daily_calls = Number(document.getElementById('sim-rm-calls').value);
    const retention_success_pct = Number(document.getElementById('sim-retention').value);
    const annual_margin_per_retained_client_usd = Number(document.getElementById('sim-margin').value);
    const fca_conversion_pct = Number(document.getElementById('sim-fca').value);
    const program_cost_usd = Number(document.getElementById('sim-cost').value);

    document.getElementById('val-rm-calls').textContent = rm_daily_calls + ' calls/day';
    document.getElementById('val-retention').textContent = retention_success_pct + '%';
    document.getElementById('val-margin').textContent = '$' + fmtNum(annual_margin_per_retained_client_usd) + ' / yr';
    document.getElementById('val-fca').textContent = fca_conversion_pct + '%';
    document.getElementById('val-cost').textContent = fmtCurrencyExact(program_cost_usd);

    try {
        const res = await fetch('/api/simulate-roi', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                rm_daily_calls,
                retention_success_pct,
                fca_conversion_pct,
                annual_margin_per_retained_client_usd,
                program_cost_usd
            })
        });
        const out = await res.json();

        document.getElementById('roi-reachable-clients').textContent = fmtNum(out.reachable_high_risk_clients);
        document.getElementById('roi-retained-clients').textContent = fmtNum(out.retained_clients);
        document.getElementById('roi-retained-rev').textContent = fmtCurrency(out.annual_retained_margin_usd);
        document.getElementById('roi-fca-rev').textContent = fmtCurrency(out.new_fca_annual_revenue_usd + out.service_resolution_benefit_usd);
        document.getElementById('roi-new-fca').textContent = fmtNum(out.new_fca_accounts);
        document.getElementById('roi-net-impact').textContent = fmtCurrency(out.net_benefit_usd);
        document.getElementById('roi-pct').textContent = (out.roi_pct >= 0 ? '+' : '') + out.roi_pct + '%';
        document.getElementById('roi-payback').textContent = out.payback_months + ' mos';

        renderRoiChart(out, program_cost_usd);
    } catch (err) {
        console.error('Error running ROI simulation:', err);
    }
}

function renderRoiChart(out, cost) {
    const maxVal = Math.max(1, out.annual_retained_margin_usd, out.net_benefit_usd, cost);
    renderNativeBars('chartRoiWaterfall', [
        {
            label: '1. Gate 2 Retained Margin (Annualized Net NII + Fee Margin)',
            valueText: '+' + fmtCurrency(out.annual_retained_margin_usd),
            pct: (out.annual_retained_margin_usd / maxVal) * 100,
            color: '#3b82f6'
        },
        {
            label: '2. Gate 3 FCA Fee Expansion (New Multi-Currency Accounts)',
            valueText: '+' + fmtCurrency(out.new_fca_annual_revenue_usd),
            pct: Math.max(6, (out.new_fca_annual_revenue_usd / maxVal) * 100),
            color: '#10b981'
        },
        {
            label: '3. Gate 1 Service & Dispute Resolution Operational Savings',
            valueText: '+' + fmtCurrency(out.service_resolution_benefit_usd),
            pct: Math.max(8, (out.service_resolution_benefit_usd / maxVal) * 100),
            color: '#e0a11b'
        },
        {
            label: '4. Annual Program, Software & RM Outreach Cost',
            valueText: '-' + fmtCurrency(cost),
            pct: (cost / maxVal) * 100,
            color: '#ef4444'
        },
        {
            label: '5. Net 12-Month Projected Scenario Benefit',
            valueText: fmtCurrency(out.net_benefit_usd) + ` (ROI: +${out.roi_pct}%)`,
            pct: (Math.max(0, out.net_benefit_usd) / maxVal) * 100,
            color: '#10b981'
        }
    ]);
}
