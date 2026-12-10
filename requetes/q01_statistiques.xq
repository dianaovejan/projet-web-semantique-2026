xquery version "3.1";
(: 5. Statistiques calculées avec XQuery :
      compétences et technologies les plus demandées,
      expérience moyenne par niveau, nombre d'offres par pays.
   $src : chemin du fichier XML (relatif à ce fichier .xq). :)
declare variable $src as xs:string external := "../xml_xsd_xsl/offres.xml";
declare variable $top as xs:integer external := 12;

let $offres := doc($src)//offre
return
<statistiques total="{count($offres)}">
  <competences>{
    let $vals := for $o in $offres
                 for $c in tokenize($o/Competences_techniques, ";")
                 let $c := normalize-space($c)
                 where $c != ""
                 return $c
    for $v in distinct-values($vals)
    let $nb := count($vals[. = $v])
    order by $nb descending, $v
    count $rang
    where $rang le $top
    return <item nom="{$v}" nb="{$nb}"/>
  }</competences>
  <technologies>{
    let $vals := for $o in $offres
                 for $t in tokenize($o/Technologies_et_outils, ";")
                 let $t := normalize-space($t)
                 where $t != ""
                 return $t
    for $v in distinct-values($vals)
    let $nb := count($vals[. = $v])
    order by $nb descending, $v
    count $rang
    where $rang le $top
    return <item nom="{$v}" nb="{$nb}"/>
  }</technologies>
  <experience_par_niveau>{
    for $niv in ("junior", "intermédiaire", "senior")
    let $exp := for $e in $offres[Niveau = $niv]/Experience_minimale_annees
                where $e castable as xs:decimal
                return xs:decimal($e)
    return <niveau nom="{$niv}" nb_offres="{count($offres[Niveau = $niv])}"
                   nb_precise="{count($exp)}"
                   moyenne="{if (exists($exp)) then round-half-to-even(avg($exp), 2) else 0}"/>
  }</experience_par_niveau>
  <pays>{
    for $p in distinct-values($offres/Pays)
    let $nb := count($offres[Pays = $p])
    order by $nb descending, $p
    return <item nom="{$p}" nb="{$nb}"/>
  }</pays>
</statistiques>
