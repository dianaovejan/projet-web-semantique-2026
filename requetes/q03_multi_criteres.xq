xquery version "3.1";
(: 7. Offres qui respectent au moins 2 des 3 critères (pays, niveau, technologie),
      triées par expérience demandée croissante ("Non précisé" à la fin). :)
declare copy-namespaces no-preserve, inherit;
declare variable $src as xs:string external := "../xml_xsd_xsl/offres.xml";
declare variable $pays as xs:string external := "France";
declare variable $niveau as xs:string external := "senior";
declare variable $tech as xs:string external := "Python";

<resultats>{
  for $o in doc($src)//offre
  let $cPays := $pays != "" and lower-case($o/Pays) = lower-case($pays)
  let $cNiv  := $niveau != "" and $o/Niveau = $niveau
  let $cTech := $tech != "" and
                (some $t in tokenize($o/Technologies_et_outils, ";")
                 satisfies lower-case(normalize-space($t)) = lower-case($tech))
  let $score := count(($cPays, $cNiv, $cTech)[. = true()])
  where $score ge 2
  let $exp := if ($o/Experience_minimale_annees castable as xs:integer)
              then xs:integer($o/Experience_minimale_annees) else 999
  order by $exp ascending, $o/@id
  return <offre id="{$o/@id}" criteres="{$score}">{$o/*}</offre>
}</resultats>
