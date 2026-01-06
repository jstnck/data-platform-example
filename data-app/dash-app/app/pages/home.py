from dash import html, register_page, dcc

register_page(__name__, path='/')

layout = html.Div([
    # Header navigation bar
    html.Div([
        dcc.Link("Home", href="/", style={'margin': '0 15px', 'color': 'white', 'textDecoration': 'none'}),
        dcc.Link("Predictions", href="/predictions", style={'margin': '0 15px', 'color': 'white', 'textDecoration': 'none'}),
    ], style={
        'backgroundColor': '#1f2937',
        'padding': '15px',
        'marginBottom': '30px'
    }),

    html.H1("Welcome to Sports Analytics"),
    html.P("Navigate to different sections using the links below:"),
    html.Ul([
        html.Li(dcc.Link("Predictions", href="/predictions")),
    ])
])
