import os
from datetime import datetime, timedelta
from dash import html, register_page, dcc, callback, Input, Output, ALL
import polars as pl
import duckdb
from dotenv import load_dotenv

load_dotenv(override=False)

register_page(__name__)

SOURCE_DB: str = os.getenv("SOURCE_DB", 'sports_analytics_dev')
MD_CONNECT_STR = f"md:{SOURCE_DB}?motherduck_token={os.environ['MOTHERDUCK_TOKEN']}"


def get_predictions_data(connect_str: str) -> pl.DataFrame:
    """Queries motherduck datamart and returns polars df"""
    query = """
        select * from dmt.dmt_ml_win_predictions
        order by game_date
    """
    with duckdb.connect(connect_str) as conn:
        return conn.sql(query).pl()

df = get_predictions_data(MD_CONNECT_STR)

# Get unique dates for the date selector
dates = sorted(df['game_date'].unique().to_list())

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

    html.H1("Game Predictions", style={'textAlign': 'center', 'marginBottom': '30px'}),

    # Date carousel
    html.Div([
        html.Button(
            date.strftime('%a %m/%d'),
            id={'type': 'date-btn', 'date': date.isoformat()},
            style={
                'margin': '5px',
                'padding': '10px 20px',
                'fontSize': '14px',
                'cursor': 'pointer',
                'border': '1px solid #ddd',
                'borderRadius': '5px',
                'backgroundColor': '#f8f9fa'
            }
        ) for date in dates
    ], style={'textAlign': 'center', 'marginBottom': '30px', 'overflowX': 'auto', 'whiteSpace': 'nowrap'}),

    # Selected date display
    html.Div(id='selected-date', style={'textAlign': 'center', 'fontSize': '20px', 'marginBottom': '20px'}),

    # Games container
    html.Div(id='games-container', style={'maxWidth': '1200px', 'margin': '0 auto'})
])


@callback(
    [Output('games-container', 'children'),
     Output('selected-date', 'children')],
    Input({'type': 'date-btn', 'date': ALL}, 'n_clicks'),
    prevent_initial_call=False
)
def display_games(n_clicks):
    from dash import ctx

    if ctx.triggered_id:
        selected_date_str = ctx.triggered_id['date']
        selected_date = datetime.fromisoformat(selected_date_str).date()
    else:
        selected_date = dates[0]

    # Filter games for selected date
    games = df.filter(pl.col('game_date') == selected_date)

    game_cards = []
    for game in games.iter_rows(named=True):
        card = html.Div([
            html.Div([
                # Away team
                html.Div([
                    html.Div(game['away_team_name'], style={
                        'fontSize': '18px',
                        'fontWeight': 'bold' if game['predicted_winner_home_away'] == 'Away' else 'normal'
                    }),
                ], style={'flex': '1', 'textAlign': 'center'}),

                # VS
                html.Div('@', style={'padding': '0 20px', 'fontSize': '16px', 'color': '#666'}),

                # Home team
                html.Div([
                    html.Div(game['home_team_name'], style={
                        'fontSize': '18px',
                        'fontWeight': 'bold' if game['predicted_winner_home_away'] == 'Home' else 'normal'
                    }),
                ], style={'flex': '1', 'textAlign': 'center'}),
            ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'space-between'}),

            # Prediction
            html.Div(f"Predicted Winner: {game['predicted_winner']}", style={
                'marginTop': '15px',
                'fontSize': '14px',
                'color': '#28a745',
                'fontWeight': 'bold',
                'textAlign': 'center'
            })
        ], style={
            'border': '1px solid #ddd',
            'borderRadius': '8px',
            'padding': '20px',
            'marginBottom': '15px',
            'backgroundColor': '#fff',
            'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
        })
        game_cards.append(card)

    date_display = selected_date.strftime('%A, %B %d, %Y')

    return game_cards, date_display
