"""Full screen for windows: a window's page presented as a Pythonista sheet.

＋ in a window's header (look.FULL_BUTTON) folds the window to its pin and
presents its current page with Pythonista's own present(), so it covers the
title bar and tabs (look.FULL_STYLE: 'fullscreen' by default, which no swipe
can dismiss; 'sheet' for a card). The page goes with its window's accessory
strip (Search's field, Files' path) and any window sheet (show_sheet), laid
out as the panel lays them: header, accessory, page, sheet over the page.
win.show_sheet while full screen shows here.

⤡ in the header, − on the window, or closing the sheet gives every part
back to its window: the same objects, so their state (scroll, a game in
progress, typed text) is just as it was.

Pythonista's own title bar is hidden: this draws the window's header
(Panel's button style and sizes, windows/views.py), ⤡ first, then the
window's own buttons, the title and emoji on the right, below the safe
area; the page keeps clear of the home indicator.
"""
import time

import ui

from . import look, places


TITLE_FONT = ('<system-bold>', 17)
EMOJI_FONT = ('<system>', 22)
BUTTON_FONT = ('<system-bold>', 15)       # as Panel._button

# A 'fullscreen' presentation takes the editor off screen, and the windows
# clock (driven from the editor's views) stops with it: taps on a web page
# (links the tile handles on its clock) were queued and never run, while
# the page's own script (the pinch) kept working. So the sheet drives the
# window's page clock itself, on the same schedule (window.next_page_tick):
# whichever clock comes first ticks, so nothing runs twice.
CLOCK_SECONDS = 1.0 / 30


class FullSheet(ui.View):

    def __init__(self, window, page_view, accessory=None, overlay=None):
        self.window = window
        self.page_view = page_view
        self.accessory = accessory       # the window's (view, height) strip, or None
        self.overlay = None              # the window's sheet over the page, or None
        self.leaving = False             # set when the window closes the sheet itself
        self.palette = window.palette
        self.tabs = []                   # the window's tabs, under the header (2+ pages)
        self.header = ui.View()
        self.add_subview(self.header)
        self.buttons = []
        self.add_header_button(look.FULL_EXIT_ICON, self.back_tapped)
        for spec in window.app_buttons:
            if spec['name'] != 'full':
                self.add_header_button(spec['icon'], self.action_for(spec))
        self.heading = ui.Label(font=TITLE_FONT, alignment=ui.ALIGN_RIGHT,
                                text_color=self.palette.text)
        self.emoji = ui.Label(font=EMOJI_FONT, alignment=ui.ALIGN_CENTER)
        self.header.add_subview(self.heading)
        self.header.add_subview(self.emoji)

        self.add_subview(page_view)
        if accessory is not None:
            self.add_subview(accessory[0])
        self.set_tabs()
        self.set_overlay(overlay)
        self.restyle()
        self.refresh()
        self.update_interval = CLOCK_SECONDS

    # --- Parts ------------------------------------------------------------

    def add_header_button(self, icon, action):
        """A header button in the window's style (Panel._button)."""
        button = ui.Button(title=icon, font=BUTTON_FONT)
        button.background_color = self.palette.background
        button.tint_color = self.palette.accent
        button.corner_radius = 8
        button.action = action
        self.header.add_subview(button)
        self.buttons.append(button)

    def action_for(self, spec):
        def tapped(sender):
            spec['action'](self.window)
        return tapped

    def set_overlay(self, view):
        """The window's sheet over the page (Window.show_sheet routes here
        while full screen); None takes it away."""
        if self.overlay is not None and self.overlay is not view:
            places.take_away(self.overlay)
        self.overlay = view
        if view is not None:
            if view.objc_instance.superview() is None:
                self.add_subview(view)
            view.bring_to_front()
        self.layout()                    # ui.View has no set_needs_layout

    def set_tabs(self):
        """The window's tabs as a strip under the header (Panel.set_tabs'
        look), when it has more than one page; the current one lit."""
        names = list(self.window.page_names())
        wanted = names if len(names) > 1 else []
        if [tab.title for tab in self.tabs] != wanted:
            for tab in self.tabs:
                self.remove_subview(tab)
            self.tabs = []
            for name in wanted:
                tab = ui.Button(title=name, font=('<system>', 13))
                tab.corner_radius = 8
                tab.action = self.tab_tapped
                self.add_subview(tab)
                self.tabs.append(tab)
        colours = self.colours()
        for tab in self.tabs:
            chosen = tab.title == self.window.page
            tab.tint_color = colours['accent'] if chosen else self.palette.dim
            tab.background_color = colours['button'] if chosen else look.CLEAR
        self.layout()

    def tab_tapped(self, sender):
        self.window.set_page(sender.title)   # stays full screen (Window._show_page_full)

    def show_page(self, view):
        """Swap the page shown (a tab while full screen); the window's sheet
        stays on top."""
        if view is self.page_view:
            return
        if self.page_view is not None:
            places.take_away(self.page_view)
        self.page_view = view
        self.add_subview(view)
        if self.overlay is not None:
            self.overlay.bring_to_front()
        self.set_tabs()

    def parts(self):
        """Every view the window lent: given back by leave_full."""
        views = [self.page_view]
        if self.accessory is not None:
            views.append(self.accessory[0])
        if self.overlay is not None:
            views.append(self.overlay)
        return views

    def colours(self):
        """The sheet's colours: the window's full look (Window.set_full_look)
        where it names one, else the palette's."""
        chosen = getattr(self.window, 'full_look', None) or {}
        palette = self.palette
        return {
            'background': chosen.get('background') or palette.panel,
            'button': chosen.get('button') or palette.background,
            'text': chosen.get('text') or palette.text,
            'accent': chosen.get('accent') or palette.accent,
        }

    def shows_header(self):
        """False when the window draws its own header (set_full_look(header=False))."""
        chosen = getattr(self.window, 'full_look', None) or {}
        return chosen.get('header', True) is not False

    def restyle(self):
        """Paint the sheet, its header and buttons (set_full_look calls this)."""
        colours = self.colours()
        self.background_color = colours['background']
        self.header.background_color = colours['background']
        for button in self.buttons:
            button.background_color = colours['button']
            button.tint_color = colours['accent']
        self.heading.text_color = colours['text']
        self.header.hidden = not self.shows_header()
        self.set_tabs()                  # lays out too

    def refresh(self):
        """Title and emoji from the window (set_title calls this)."""
        self.heading.text = self.window.title
        self.emoji.text = self.window.emoji

    # --- Clock and layout -------------------------------------------------

    def update(self):
        """The page clock while the sheet is up (see CLOCK_SECONDS)."""
        window = self.window
        now = time.time()
        if now < window.next_page_tick:
            return
        window.next_page_tick = now + look.FULL_PAGE_TICK_SECONDS
        window._tick_pages(now)

    def safe_insets(self):
        """(top, bottom) the screen keeps for the status bar and the home
        indicator; 0 where there is none (a 'sheet' card)."""
        try:
            insets = self.objc_instance.safeAreaInsets(restype=places.UIEdgeInsets,
                                                        argtypes=[])
            return float(insets.top), float(insets.bottom)
        except Exception:
            return 0.0, 0.0

    def layout(self):
        width = self.width
        top, bottom = self.safe_insets()
        header_height = look.HEADER_HEIGHT if self.shows_header() else 0
        size, gap = look.HEADER_BUTTON_SIZE, look.HEADER_BUTTON_GAP

        self.header.frame = (0, top, width, header_height)
        x = look.EDGE
        y = (header_height - size) / 2.0
        for button in self.buttons:
            button.frame = (x, y, size, size)
            x += size + gap
        emoji_width = look.EMOJI_GRIP_WIDTH
        self.emoji.frame = (width - look.EDGE - emoji_width, 0, emoji_width, header_height)
        self.heading.frame = (x + gap, 0,
                              max(0, width - look.EDGE - emoji_width - x - 2 * gap),
                              header_height)

        y = top + header_height
        if self.tabs:
            tab_width = (width - 2 * look.EDGE) / float(len(self.tabs))
            tab_font = ('<system>', 13 if tab_width >= 72 else 11)
            for number, tab in enumerate(self.tabs):
                tab.frame = (look.EDGE + number * tab_width, y, max(0, tab_width - 4), look.TAB_HEIGHT)
                tab.font = tab_font
            y += look.TAB_HEIGHT
        if self.accessory is not None:
            view, height = self.accessory
            view.frame = (0, y, width, height)
            y += height
        page_frame = (0, y, width, max(0, self.height - bottom - y))
        self.page_view.frame = page_frame
        if self.overlay is not None:
            self.overlay.frame = page_frame

    # --- Leaving ------------------------------------------------------------

    def back_tapped(self, sender):
        self.window.leave_full()

    def will_close(self):
        # Closed by Pythonista itself (a 'sheet' card swiped away): give the
        # parts back.
        if not self.leaving:
            self.window.leave_full(sheet_closing=True)