# Reuse the R262 materials by name so the repaired forms match the existing After Rain surfaces.
slate=m60('Welsh | blue black');slate2=m60('Welsh | pearl')
buff=mat('Grey buff brick');brick=mat('Sooted red stock');yellow=mat('Weathered London stock')
lead=mat('Dressed lead');lime=mat('Lime coping');cap=mat('Aged hip dressing')
iron=mat('Blackened steel');black=mat('Carbon and flue');clay=mat('Chimney clay 1')
zinc=mat('Zinc flashing')
glass=m60('Overcast | laminated glass');pane=m60('Skylight | cool grey');dull=m60('Bloom | soot')
brown=m60('Lintel | old oak');light=m60('Blind | linen');sash=m60('Frames | linseed')
bronze=m60('Oxidised bronze');ash=m60('Grey Bath stone');cop=m60('Honed stone')
old=m60('Lichen stock');warm=m60('Hearth');tar=m60('Gravel and tar');patina=m60('Lightly oxidised flashing')
missing=[]
def r262(name,rgb=(.3,.3,.3)):
 m=D.materials.get('R262 | '+name)
 if m is None:
    missing.append(name);m=solid(name,rgb)
 return m
grout=r262('Dark hydraulic lime');shadow=r262('Lightwell sandstone in shade');channel=r262('Cast drainage slot')
leadcap=r262('Raised lead joint')
rail=r262('Iron rain rail');blue=r262('Crown glass | silver-blue');blue2=r262('Crown glass | deep')
greyglass=r262('Crown glass | smoky');windowglass=r262('Lantern | historic sash')
copper=r262('Verdigris | rain-washed upper lantern');copper2=r262('Copper valley')
chalk=r262('Stone | pale carved face');cloudslate=r262('Valleys | aged slate');dry=r262('Broad lead pans')
bricksoot=r262('Soot line');limestone=r262('Service wall')
court=r262('Fountain Court | warm granite, damp around drainage');flags=r262('Yorkstone | large staggered flags')
pavers=r262('Yorkstone | turned border');terraceMat=r262('Riverside | wet paving');setts=r262('Mews | motor setts')
bedrock=r262('Lightwells | bleached flagstones');ledge=r262('Exposed ledge')
log('MATERIALS missing',missing)
assert not missing,missing
