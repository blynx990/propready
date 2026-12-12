/* Static fallback catalogue (mirrors content/catalog.json). Used when /api/catalog is unavailable. */
window.EFA_CATALOG = {
  divisions: [
    {
      id: 'prop', number: '01', title_fr: 'Prop Firm', title_en: 'Prop Firm',
      academies: [
        { id: 1, slug: 'pf-fund', title_fr: 'Fondamentaux & industrie des Prop Firms', title_en: 'Prop Firm Fundamentals & Industry', modules: [
          ['pf-fund-01', "Comprendre l'industrie du prop trading", 'Understanding the Prop Trading Industry'],
          ['pf-fund-02', 'Capital personnel et capital évalué', 'Personal Capital vs Evaluated Capital'],
          ['pf-fund-03', 'Business model et sources de revenus', 'Business Model & Revenue Streams'],
          ['pf-fund-04', 'Challenges 1-Step, 2-Step et Instant Funding', '1-Step, 2-Step & Instant Funding Challenges'],
          ['pf-fund-05', 'Profit target, daily drawdown et maximum drawdown', 'Profit Target, Daily & Maximum Drawdown'],
          ['pf-fund-06', 'Payouts, scaling et règles contractuelles', 'Payouts, Scaling & Contract Rules']
        ]},
        { id: 2, slug: 'pf-trade', title_fr: 'Trading professionnel & gestion du risque', title_en: 'Professional Trading & Risk Management', modules: [
          ['pf-trade-01', 'Fonctionnement des marchés : forex, indices, matières premières', 'How Markets Work: Forex, Indices, Commodities'],
          ['pf-trade-02', 'Structure du marché : tendances, ranges et volatilité', 'Market Structure: Trends, Ranges & Volatility'],
          ['pf-trade-03', 'Supports, résistances et zones de liquidité', 'Support, Resistance & Liquidity Zones'],
          ['pf-trade-04', 'Market Structure : BOS, CHoCH et Order Blocks', 'Market Structure: BOS, CHoCH & Order Blocks'],
          ['pf-trade-05', 'Price action et analyse multi-timeframe', 'Price Action & Multi-Timeframe Analysis'],
          ['pf-trade-06', 'Stratégies : breakout, pullback, reversal, trend following', 'Strategies: Breakout, Pullback, Reversal, Trend Following'],
          ['pf-trade-07', 'Risk/reward, position sizing et gestion du drawdown', 'Risk/Reward, Position Sizing & Drawdown Management'],
          ['pf-trade-08', 'Psychologie, journal de trading et backtesting', 'Trading Psychology, Journaling & Backtesting']
        ]},
        { id: 3, slug: 'pf-sales', title_fr: 'Vente & développement commercial Prop Firm', title_en: 'Prop Firm Sales & Business Development', modules: [
          ['pf-sales-01', 'Comprendre le profil du trader', 'Understanding the Trader Profile'],
          ['pf-sales-02', 'Segmentation des prospects', 'Prospect Segmentation'],
          ['pf-sales-03', 'Qualification et discovery', 'Lead Qualification & Discovery'],
          ['pf-sales-04', "Présentation d'un challenge", 'Presenting a Challenge'],
          ['pf-sales-05', 'Vendre par la valeur', 'Selling by Value'],
          ['pf-sales-06', 'Objections : prix, confiance, règles et payouts', 'Objections: Price, Trust, Rules & Payouts'],
          ['pf-sales-07', 'Closing avancé', 'Advanced Closing'],
          ['pf-sales-08', 'Rétention, fidélisation, CRM et performance', 'Retention, Loyalty, CRM & Performance']
        ]}
      ]
    },
    {
      id: 'broker', number: '02', title_fr: 'Broker', title_en: 'Broker',
      academies: [
        { id: 4, slug: 'br-mkt', title_fr: 'Brokerage & marchés financiers', title_en: 'Brokerage & Financial Markets', modules: [
          ['br-mkt-01', "Qu'est-ce qu'un broker ?", 'What Is a Broker?'],
          ['br-mkt-02', 'Broker traditionnel et broker CFD', 'Traditional Broker vs CFD Broker'],
          ['br-mkt-03', 'Forex, indices, actions, matières premières et crypto', 'Forex, Indices, Stocks, Commodities & Crypto'],
          ['br-mkt-04', 'Fonctionnement des paires de devises', 'How Currency Pairs Work'],
          ['br-mkt-05', 'Spread, commission, swap et slippage', 'Spread, Commission, Swap & Slippage'],
          ['br-mkt-06', 'Levier, marge et liquidation', 'Leverage, Margin & Liquidation'],
          ['br-mkt-07', 'Market maker, STP et ECN', 'Market Maker, STP & ECN'],
          ['br-mkt-08', 'Exécution des ordres et liquidité', 'Order Execution & Liquidity']
        ]},
        { id: 5, slug: 'br-ops', title_fr: 'Opérations broker & conformité', title_en: 'Broker Operations & Compliance', modules: [
          ['br-ops-01', 'Ouverture et vérification de comptes', 'Account Opening & Verification'],
          ['br-ops-02', 'KYC et AML', 'KYC & AML'],
          ['br-ops-03', 'Dépôts et retraits', 'Deposits & Withdrawals'],
          ['br-ops-04', 'MT4, MT5 et plateformes propriétaires', 'MT4, MT5 & Proprietary Platforms'],
          ['br-ops-05', 'Back office et CRM', 'Back Office & CRM'],
          ['br-ops-06', 'Réclamations, litiges et protection des clients', 'Complaints, Disputes & Client Protection'],
          ['br-ops-07', 'Réglementation, juridictions et conformité', 'Regulation, Jurisdictions & Compliance']
        ]},
        { id: 6, slug: 'br-sales', title_fr: 'Vente broker & gestion de clientèle', title_en: 'Broker Sales & Client Management', modules: [
          ['br-sales-01', 'Acquisition et qualification', 'Acquisition & Qualification'],
          ['br-sales-02', 'Analyse des besoins du client', 'Client Needs Analysis'],
          ['br-sales-03', 'Présentation des produits', 'Product Presentation'],
          ['br-sales-04', 'Discovery et psychologie commerciale', 'Discovery & Sales Psychology'],
          ['br-sales-05', 'Gestion des objections', 'Objection Handling'],
          ['br-sales-06', 'Closing éthique', 'Ethical Closing'],
          ['br-sales-07', 'Account management et réactivation', 'Account Management & Reactivation'],
          ['br-sales-08', 'Leadership d’équipe et KPI', 'Team Leadership & KPIs']
        ]}
      ]
    }
  ]
};
/* normalise tuples to objects */
window.EFA_CATALOG.divisions.forEach(d => d.academies.forEach(a => {
  a.modules = a.modules.map((m, i) => Array.isArray(m) ? { id: m[0], number: i + 1, title_fr: m[1], title_en: m[2], available: false } : m);
}));
