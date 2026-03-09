from typing import List
from app.schemas import MouseEvent as SchemaMouseEvent
from feature_extraction.mouse_actions import ActionType, MouseEvent, MouseState, MouseAction
from feature_extraction.mouse_sessions import Session

def parse_mouse_events(schema_events: List[SchemaMouseEvent]) -> List[MouseAction]:
    mouse_events = []
    actions = []
    
    prev_event = None
    for i, schema_event in enumerate(schema_events):
        time = schema_event.timestamp
        x = schema_event.x
        y = schema_event.y
        button = schema_event.button
        state = schema_event.state

        mouse_event = MouseEvent(time, x, y, button, state)

        if mouse_event.state == MouseState.RELEASED:
            if prev_event is not None and prev_event.state == MouseState.PRESSED:
                mouse_events.append(mouse_event)
                actions.append(MouseAction(ActionType.PC, mouse_events))
                mouse_events = []
            elif prev_event is not None and prev_event.state == MouseState.DRAGGED:
                mouse_events.append(mouse_event)
                actions.append(MouseAction(ActionType.DD, mouse_events))
                mouse_events = []
            else:
                mouse_events.append(mouse_event)
        elif mouse_event.state == MouseState.PRESSED:
            if i + 1 < len(schema_events):
                next_event = schema_events[i + 1]
                if MouseState(next_event.state) == MouseState.DRAGGED:
                    if len(mouse_events) > 0:
                        actions.append(MouseAction(ActionType.MM, mouse_events))
                    mouse_events = [mouse_event]
                else:
                    mouse_events.append(mouse_event)
            else:
                mouse_events.append(mouse_event)
        else:
            mouse_events.append(mouse_event)

        prev_event = mouse_event

    actions = [action for action in actions if len(action.events) >= 2]

    for action in actions:
        action.calculate_features()

    return actions

def extract_mouse_features(events: List[SchemaMouseEvent]) -> List[float]:
    actions = parse_mouse_events(events)
    session = Session(actions, 'human')
    session_feature_row = session.calculate_features('all')
    return session_feature_row
