xquery version "3.1";
(: 6. Offres qui demandent AU MOINS le niveau EQF choisi par l'utilisateur.
   $eqfMin : 5, 6, 7 ou 8. Le niveau est extrait du libellé "EQF Level N - ...". :)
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
