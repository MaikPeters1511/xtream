# -*- coding: utf-8 -*-
# Python 3

#Always pay attention to the translations in the menu!
# Sprachauswahl für Hoster enthalten.
# Ajax Suchfunktion enthalten.
# HTML LangzeitCache hinzugefügt
# showValue:     24 Stunden
# showAllSeries: 24 Stunden
# showEpisodes:   4 Stunden
# SSsearch:      24 Stunden
    
# 2022-12-06 Heptamer - Suchfunktion überarbeitet
# 2026-12-02 Anpassung an das neue AniWorld-Seitendesign

import ast
import re
import xbmcgui

from resources.lib.handler.ParameterHandler import ParameterHandler
from resources.lib.handler.requestHandler import cRequestHandler
from resources.lib.logger import logger
from resources.lib.tools import cParser, cUtil
from resources.lib.gui.guiElement import cGuiElement
from resources.lib.config import cConfig
from resources.lib.gui.gui import cGui
from html import unescape
from urllib.parse import quote_plus

SITE_IDENTIFIER = 'aniworld'
SITE_NAME = 'AniWorld'
SITE_ICON = 'aniworld.png'

# Global search function is thus deactivated!
if cConfig().getSetting('global_search_' + SITE_IDENTIFIER) == 'false':
    SITE_GLOBAL_SEARCH = False
    logger.info('-> [SitePlugin]: globalSearch for %s is deactivated.' % SITE_NAME)

# Domain Abfrage
DOMAIN = cConfig().getSetting('plugin_' + SITE_IDENTIFIER + '.domain') # Domain Auswahl über die xStream Einstellungen möglich
STATUS = cConfig().getSetting('plugin_' + SITE_IDENTIFIER + '_status') # Status Code Abfrage der Domain
ACTIVE = cConfig().getSetting('plugin_' + SITE_IDENTIFIER) # Ob Plugin aktiviert ist oder nicht

URL_MAIN = 'https://' + DOMAIN
# URL_MAIN = 'https://aniworld.to'
URL_SERIES = URL_MAIN + '/animes'
URL_POPULAR = URL_MAIN + '/beliebte-animes'
URL_NEW_EPISODES = URL_MAIN + '/neue-episoden'
URL_NEW_ANIMES = URL_MAIN          # "Neue Animes" Sektion liegt auf der Startseite
URL_SEARCH = URL_MAIN + '/suche?tab=shows&term='

def _request(sUrl, caching=True, ignoreErrors=False):
    oRequest = cRequestHandler(sUrl, caching=caching, ignoreErrors=ignoreErrors)
    # Zeilenumbrüche behalten: die Attribute stehen im HTML auf eigenen Zeilen
    oRequest.removeNewLines(False)
    return oRequest.request() or ''


def _absUrl(sUrl):
    sUrl = unescape(sUrl).strip()
    return URL_MAIN + sUrl if sUrl.startswith('/') else sUrl


def _seriesUrl(sUrl):
    """Absolute Serien-URL ohne Staffel- und Episodenanteil."""
    return _absUrl(re.sub(r'/staffel-\d+.*$', '', sUrl))


def _attr(sHtml, sName):
    match = re.search(r'\s%s="([^"]*)"' % sName, sHtml)
    return unescape(match.group(1)).strip() if match else ''


def _image(sHtml):
    """Erstes Bild eines Blocks; data-src (Lazy Load) hat Vorrang vor src."""
    for sName in ('data-src', 'src'):
        match = re.search(r'<img[^>]*?\s%s="(?!data:)([^"]+)"' % sName, sHtml)
        if match:
            return _absUrl(match.group(1))
    return ''


def _description(sHtml):
    isMatch, sDesc = cParser.parseSingleResult(sHtml, r'<span data-desc-body>(.*?)</span>')
    return unescape(re.sub(r'<[^>]*>', '', sDesc)).strip() if isMatch else ''


def _addSeries(oGui, sUrl, sName, sThumbnail='', sDesc='', total=0):
    params = ParameterHandler()
    oGuiElement = cGuiElement(sName, SITE_IDENTIFIER, 'showSeasons')
    oGuiElement.setMediaType('tvshow')
    oGuiElement.setTVShowTitle(sName)
    if sThumbnail:
        oGuiElement.setThumbnail(sThumbnail)
    if sDesc:
        oGuiElement.setDescription(sDesc)
    params.setParam('sUrl', sUrl)
    params.setParam('TVShowTitle', sName)
    params.setParam('sName', sName)
    oGui.addFolder(oGuiElement, params, True, total)


def load(): # Menu structure of the site plugin
    logger.info('Load %s' % SITE_NAME)
    xbmcgui.Window(10000).clearProperty('xstream.aniworld.lastSearchText')
    params = ParameterHandler()
    username = cConfig().getSetting('aniworld.user')    # Username
    password = cConfig().getSetting('aniworld.pass')    # Password
    if username == '' or password == '':                # If no username and password were set, close the plugin!
        xbmcgui.Dialog().ok(cConfig().getLocalizedString(30241), cConfig().getLocalizedString(30263))   # Info Dialog!
    else:
        # Neues  (Neue Animes + Neue Folgen)
        cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30813), SITE_IDENTIFIER, 'showNeues'), params)
        # Beliebte Animes
        params.setParam('sUrl', URL_POPULAR)
        cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30519), SITE_IDENTIFIER, 'showEntries'), params)
        # Genres (lädt direkt die Genre-Liste)
        params.setParam('sUrl', URL_MAIN)
        params.setParam('sCont', 'homeContentGenresList')
        cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30815), SITE_IDENTIFIER, 'showValue'), params)
        # A-Z (direkt in die Buchstaben-Auswahl)
        params = ParameterHandler()
        params.setParam('sUrl', URL_MAIN)
        params.setParam('sCont', 'catalogNav')
        cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30814), SITE_IDENTIFIER, 'showValue'), params)
        # Suche
        cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30520), SITE_IDENTIFIER, 'showSearch'), params)
        cGui().setEndOfDirectory()


def showNeues():
    """Submenu: Neue Animes + Neue Folgen"""
    params = ParameterHandler()
    # Neue Animes
    params.setParam('sUrl', URL_NEW_ANIMES)
    cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30561), SITE_IDENTIFIER, 'showNewAnimes'), params)  # New Animes
    # Neue Folgen
    params.setParam('sUrl', URL_NEW_EPISODES)
    cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30516), SITE_IDENTIFIER, 'showNewEpisodes'), params)
    cGui().setEndOfDirectory()


def showAZMenu():
    """Submenu: Alle Serien + Von A-Z"""
    params = ParameterHandler()
    # Alle Serien
    params.setParam('sUrl', URL_SERIES)
    cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30518), SITE_IDENTIFIER, 'showAllSeries'), params)
    # Von A-Z
    params.setParam('sUrl', URL_MAIN)
    params.setParam('sCont', 'catalogNav')
    cGui().addFolder(cGuiElement(cConfig().getLocalizedString(30517), SITE_IDENTIFIER, 'showValue'), params)
    cGui().setEndOfDirectory()


def showNewAnimes(entryUrl=False, sGui=False):
    """Die Sektion "Neu auf AniWorld" der Startseite."""
    oGui = sGui if sGui else cGui()
    if not entryUrl:
        entryUrl = ParameterHandler().getValue('sUrl')
    sHtmlContent = _request(entryUrl, ignoreErrors=(sGui is not False))
    isMatch, sContainer = cParser.parseSingleResult(sHtmlContent, r'id="v2-new-title".*?<ul[^>]*>(.*?)</ul>')
    aResult = re.findall(r'<a\s+href="(/anime/[^"]+)"[^>]*>(.*?)</a>', sContainer, re.S) if isMatch else []
    if not aResult:
        logger.info('[%s] showNewAnimes: Keine Einträge gefunden.' % SITE_NAME)
        if not sGui: oGui.showInfo()
        return

    for sUrl, sCard in aResult:
        sName = re.search(r'class="v2-poster__title"[^>]*?title="([^"]+)"', sCard)
        if not sName:
            continue
        sGenre = re.search(r'class="v2-poster__sub"[^>]*>([^<]+)<', sCard)
        sDesc = '[B]Genre:[/B] ' + unescape(sGenre.group(1)).strip() if sGenre else ''
        _addSeries(oGui, _seriesUrl(sUrl), unescape(sName.group(1)).strip(), _image(sCard), sDesc, len(aResult))

    if not sGui:
        oGui.setView('tvshows')
        oGui.setEndOfDirectory()


def showValue():
    """Genre-Liste (Startseite) oder Buchstaben-Auswahl (Katalogseite)."""
    params = ParameterHandler()
    if params.getValue('sCont') == 'catalogNav':
        sHtmlContent = _request(URL_SERIES)
        pattern = r'<a\s+href="([^"]*/katalog/[^"]+)"[^>]*>\s*([^<]+?)\s*</a>'
    else:
        isMatch, sHtmlContent = cParser.parseSingleResult(_request(URL_MAIN), r'<ul class="v2-genres">(.*?)</ul>')
        sHtmlContent = sHtmlContent if isMatch else ''
        pattern = r'<a\s+href="([^"]*/genre/[^"]+)"[^>]*>\s*([^<]+?)\s*</a>'
    aResult = re.findall(pattern, sHtmlContent)
    if not aResult:
        cGui().showInfo()
        return

    for sUrl, sName in aResult:
        params.setParam('sUrl', _absUrl(sUrl))
        cGui().addFolder(cGuiElement(unescape(sName), SITE_IDENTIFIER, 'showEntries'), params)
    cGui().setEndOfDirectory()


def showAllSeries(entryUrl=False, sGui=False, sSearchText=False):
    oGui = sGui if sGui else cGui()
    params = ParameterHandler()
    if not entryUrl: entryUrl = params.getValue('sUrl')
    sHtmlContent = _request(entryUrl, ignoreErrors=(sGui is not False))
    pattern = '<a[^>]*href="(\\/anime\\/[^"]*)"[^>]*>(.*?)</a>'
    isMatch, aResult = cParser.parse(sHtmlContent, pattern)
    if not isMatch:
        if not sGui: oGui.showInfo()
        return

    total = len(aResult)
    for sUrl, sName in aResult:
        sName = unescape(sName).strip()
        if sSearchText and not cParser.search(sSearchText, sName):
            continue
        _addSeries(oGui, _seriesUrl(sUrl), sName, total=total)
    if not sGui:
        oGui.setView('tvshows')
        oGui.setEndOfDirectory()


def showNewEpisodes(entryUrl=False, sGui=False):
    oGui = sGui if sGui else cGui()
    if not entryUrl:
        entryUrl = ParameterHandler().getValue('sUrl')
    sHtmlContent = _request(entryUrl, ignoreErrors=(sGui is not False))
    aResult = []
    for sRow in re.findall(r'<tr[^>]*>(.*?)</tr>', sHtmlContent, re.S):
        link = re.search(r'<a\s+href="(/anime/[^"]+)"[^>]*>([^<]+)</a>', sRow)
        if link:
            badges = re.findall(r'class="badge[^"]*">\s*([SE]\d+)\s*<', sRow)
            aResult.append((link.group(1), unescape(link.group(2)).strip(), ''.join(badges)))
    if not aResult:
        if not sGui: oGui.showInfo()
        return

    total = len(aResult)
    for sUrl, sName, sInfo in aResult:
        params = ParameterHandler()
        oGuiElement = cGuiElement(sName, SITE_IDENTIFIER, 'showSeasons')
        oGuiElement.setMediaType('tvshow')
        oGuiElement.setTitle(('%s %s' % (sName, sInfo)).strip())
        params.setParam('sUrl', _seriesUrl(sUrl))
        params.setParam('TVShowTitle', sName)
        oGui.addFolder(oGuiElement, params, True, total)
    if not sGui:
        oGui.setView('tvshows')
        oGui.setEndOfDirectory()


def showEntries(entryUrl=False, sGui=False):
    """Kachel-Listen: Beliebte Animes, Genres und A-Z."""
    oGui = sGui if sGui else cGui()
    if not entryUrl:
        entryUrl = ParameterHandler().getValue('sUrl')
    sHtmlContent = _request(entryUrl, ignoreErrors=(sGui is not False))
    aResult = {}
    for sUrl, sCard in re.findall(r'<a\s+href="([^"]+)"\s+class="show-card[^"]*"[^>]*>(.*?)</a>', sHtmlContent, re.S):
        sName = _attr(sCard, 'alt')
        if sName:
            aResult.setdefault(_seriesUrl(sUrl), (sName, _image(sCard)))
    if not aResult:
        if not sGui: oGui.showInfo()
        return

    for sUrl, (sName, sThumbnail) in aResult.items():
        _addSeries(oGui, sUrl, sName, sThumbnail, total=len(aResult))
    if not sGui:
        isNextPage, sNextUrl = cParser.parseSingleResult(sHtmlContent, r'href="([^"]+)"[^>]*rel="next"')
        if isNextPage:
            params = ParameterHandler()
            params.setParam('sUrl', _absUrl(sNextUrl))
            oGui.addNextPage(SITE_IDENTIFIER, 'showEntries', params)
        oGui.setView('tvshows')
        oGui.setEndOfDirectory()


def showSeasons():
    params = ParameterHandler()
    sUrl = params.getValue('sUrl')
    sTVShowTitle = params.getValue('TVShowTitle')
    sHtmlContent = _request(sUrl)
    seasons = {}
    for sTag in re.findall(r'<a\s[^>]*data-season-pill="\d+"[^>]*>', sHtmlContent):
        seasons[int(_attr(sTag, 'data-season-pill'))] = _absUrl(_attr(sTag, 'href'))
    if not seasons:
        cGui().showInfo()
        return

    sDesc = _description(sHtmlContent)
    isPoster, sPoster = cParser.parseSingleResult(sHtmlContent, r'class="series-hero__poster">(.*?)</picture>')
    sThumbnail = _image(sPoster) if isPoster else ''

    total = len(seasons)
    for iSeason, sSeasonUrl in sorted(seasons.items()):
        isMovie = iSeason == 0
        sName = cConfig().getLocalizedString(30559) if isMovie else '%s %d' % (cConfig().getLocalizedString(30512), iSeason)
        oGuiElement = cGuiElement(sName, SITE_IDENTIFIER, 'showEpisodes')
        oGuiElement.setMediaType('movie' if isMovie else 'season')
        if sThumbnail:
            oGuiElement.setThumbnail(sThumbnail)
        if sDesc:
            oGuiElement.setDescription(sDesc)
        if not isMovie:
            oGuiElement.setTVShowTitle(sTVShowTitle)
            oGuiElement.setSeason(str(iSeason))
        params.setParam('sSeason', str(iSeason))
        params.setParam('sThumbnail', sThumbnail)
        params.setParam('sUrl', sSeasonUrl)
        cGui().addFolder(oGuiElement, params, True, total)
    cGui().setView('seasons')
    cGui().setEndOfDirectory()


def showEpisodes():
    params = ParameterHandler()
    sUrl = params.getValue('sUrl')
    sTVShowTitle = params.getValue('TVShowTitle')
    sSeason = params.getValue('sSeason') or '0'
    sThumbnail = params.getValue('sThumbnail')
    isMovieList = sUrl.endswith(('/staffel-0', '/filme'))
    sHtmlContent = _request(sUrl)
    aResult = []
    for sTag, sRow in re.findall(r'(<tr[^>]*class="episode-row[^"]*"[^>]*>)(.*?)</tr>', sHtmlContent, re.S):
        link = re.search(r"window\.location='([^']+)'", sTag)
        number = re.search(r'episode-number-cell">\s*(\d+)\s*<', sRow)
        if not link or not number or 'watch-link' not in sRow:  # ohne Stream = noch nicht verfügbar
            continue
        titles = []
        for sClass in ('episode-title-ger', 'episode-title-eng'):
            title = re.search(r'%s"\s+title="([^"]*)"' % sClass, sRow)
            titles.append(unescape(title.group(1)).strip() if title else '')
        aResult.append((int(number.group(1)), link.group(1), titles))
    if not aResult:
        cGui().showInfo()
        return

    sDesc = _description(sHtmlContent)
    total = len(aResult)
    for iEpisode, sEpisodeUrl, titles in aResult:
        titles = [t for t in titles if t]
        sName = '%d - ' % iEpisode
        sName += ' - '.join(titles) if isMovieList else (titles[0] if titles else '')
        oGuiElement = cGuiElement(sName, SITE_IDENTIFIER, 'showHosters')
        oGuiElement.setMediaType('movie' if isMovieList else 'episode')
        if sThumbnail:
            oGuiElement.setThumbnail(sThumbnail)
        if sDesc:
            oGuiElement.setDescription(sDesc)
        if not isMovieList:
            oGuiElement.setSeason(sSeason)
            oGuiElement.setEpisode(iEpisode)
            oGuiElement.setTVShowTitle(sTVShowTitle)
        params.setParam('sUrl', _absUrl(sEpisodeUrl))
        params.setParam('entryUrl', sUrl)
        cGui().addFolder(oGuiElement, params, False, total)
    cGui().setView('movies' if isMovieList else 'episodes')
    cGui().setEndOfDirectory()


def showHosters():
    hosters = []
    sHtmlContent = _request(ParameterHandler().getValue('sUrl'), caching=False)
    # data-language-id: 1 = Deutsch, 2 = Japanisch mit englischen Untertiteln, 3 = Japanisch mit deutschen Untertiteln
    labels = {'1': '(DE)', '2': '(JPN) Sub: (EN)', '3': '(JPN) Sub: (DE)'}
    # Einstellung prefLanguage: 0 = alle, 1 = Deutsch, 2 = Englisch (nicht vorhanden), 3 = Japanisch
    wanted = {'1': ('1',), '2': (), '3': ('2', '3')}.get(cConfig().getSetting('prefLanguage'), tuple(labels))
    for sButton in re.findall(r'<button[^>]*class="[^"]*link-box[^"]*"[^>]*>', sHtmlContent):
        sUrl = _attr(sButton, 'data-play-url')
        sName = _attr(sButton, 'data-provider-name')
        sLang = _attr(sButton, 'data-language-id')
        if not sUrl or not sName or sLang not in wanted:
            continue
        if cConfig().isBlockedHoster(sName)[0]: continue # Hoster aus settings.xml oder deaktivierten Resolver ausschließen
        sQuality = '720'
        hoster = {'link': [sUrl, sName], 'name': sName, 'displayedName': '%s [I]%s [%sp][/I]' % (sName, labels[sLang], sQuality), 'quality': sQuality, 'languageCode': labels[sLang]} # Language Code für hoster.py Sprache Prio
        hosters.append(hoster)
    if hosters:
        hosters.append('getHosterUrl')
    else:
        cGui().showLanguage()
    return hosters


def getHosterUrl(hUrl):
    if type(hUrl) == str: hUrl = ast.literal_eval(hUrl)
    # Der Weiterleitungslink funktioniert ohne Login
    Request = cRequestHandler(URL_MAIN + hUrl[0], caching=False)
    Request.addHeaderEntry('Referer', ParameterHandler().getValue('entryUrl'))
    Request.addHeaderEntry('Upgrade-Insecure-Requests', '1')
    Request.request()
    sUrl = Request.getRealUrl()

    if 'voe' in hUrl[1].lower():
        isBlocked, sDomain = cConfig().isBlockedHoster(sUrl)  # Die funktion gibt 2 werte zurück!
        if isBlocked:  # Voe Pseudo sDomain nicht bekannt in resolveUrl
            sUrl = sUrl.replace(sDomain, 'voe.sx')

    return [{'streamUrl': sUrl, 'resolved': False}]


def showSearch():
    # Check if we have a cached search text (e.g. coming back from playback)
    win = xbmcgui.Window(10000)
    sSearchText = win.getProperty('xstream.aniworld.lastSearchText')
    if not sSearchText:
        sSearchText = cGui().showKeyBoard(sHeading=cConfig().getLocalizedString(30281))
        if not sSearchText: return
        win.setProperty('xstream.aniworld.lastSearchText', sSearchText)
    _search(False, sSearchText)
    cGui().setEndOfDirectory()


def _search(oGui, sSearchText):
    SSsearch(oGui, sSearchText)


def SSsearch(sGui=False, sSearchText=False):
    oGui = sGui if sGui else cGui()
    params = ParameterHandler()
    sSearchText = sSearchText or params.getValue('sSearchText')
    if not sSearchText:
        return
    sUrl = params.getValue('sNextUrl') if not sGui else False
    sHtmlContent = _request(sUrl or URL_SEARCH + quote_plus(sSearchText), ignoreErrors=(sGui is not False))
    aResult = {}
    for sCard in sHtmlContent.split('class="card cover-card')[1:]:
        link = re.search(r'href="(/anime/[^"]+)"', sCard)
        sName = _attr(sCard.split('</a>')[0], 'alt')
        if link and sName:
            aResult.setdefault(_seriesUrl(link.group(1)), (sName, _image(sCard)))
    if not aResult:
        if not sGui: oGui.showInfo()
        return

    for sUrl, (sName, sThumbnail) in aResult.items():
        _addSeries(oGui, sUrl, sName, sThumbnail, total=len(aResult))
    if not sGui:
        isNextPage, sNextUrl = cParser.parseSingleResult(sHtmlContent, r'href="([^"]+)"[^>]*rel="next"')
        if isNextPage:
            params.setParam('sSearchText', sSearchText)
            params.setParam('sNextUrl', _absUrl(sNextUrl))
            oGui.addNextPage(SITE_IDENTIFIER, 'SSsearch', params)
        oGui.setView('tvshows')
