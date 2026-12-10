xquery version "3.1";

declare copy-namespaces no-preserve, inherit;
declare variable $src as xs:string external := "../xml_xsd_xsl/offres.xml";
declare variable $eqfMin as xs:integer external := 7;

<resultats eqfMin="{$eqfMin}">{
  for $o in doc($src)//offre
  let $niv := xs:integer(replace($o/Niveau_EQF_minimum, "^EQF Level (\d).*$", "$1"))
  where $niv ge $eqfMin
  order by $niv descending, $o/@id
  return $o
}</resultats>
