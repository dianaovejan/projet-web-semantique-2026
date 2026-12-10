<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="html" encoding="UTF-8" indent="yes"/>

  <xsl:template match="/offres">
    <div class="xsl-container">
      <table class="xsl-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Poste</th>
            <th>Entreprise</th>
            <th>Pays</th>
            <th>Niveau</th>
            <th>Exp. min (ans)</th>
            <th>EQF</th>
            <th>Technologies</th>
          </tr>
        </thead>
        <tbody>
          <xsl:apply-templates select="offre"/>
        </tbody>
      </table>
    </div>
  </xsl:template>

  <xsl:template match="offre">
    <xsl:variable name="niv" select="normalize-space(Niveau)"/>
    <xsl:variable name="row-class">
      <xsl:choose>
        <xsl:when test="$niv = 'junior'">bg-junior</xsl:when>
        <xsl:when test="$niv = 'intermédiaire'">bg-intermediaire</xsl:when>
        <xsl:when test="$niv = 'senior'">bg-senior</xsl:when>
        <xsl:otherwise>bg-default</xsl:otherwise>
      </xsl:choose>
    </xsl:variable>

    <tr class="{$row-class}">
      <td><strong><xsl:value-of select="@id"/></strong></td>
      <td>
        <a href="{Lien_de_l_offre}" target="_blank" rel="noopener noreferrer">
          <xsl:value-of select="Titre_original"/>
        </a>
      </td>
      <td><xsl:value-of select="Entreprise"/></td>
      <td><xsl:value-of select="Pays"/></td>
      <td><span class="badge-niv"><xsl:value-of select="Niveau"/></span></td>
      <td><xsl:value-of select="Experience_minimale_annees"/></td>
      <td><xsl:value-of select="Niveau_EQF_minimum"/></td>
      <td><xsl:value-of select="Technologies_et_outils"/></td>
    </tr>
  </xsl:template>
</xsl:stylesheet>
